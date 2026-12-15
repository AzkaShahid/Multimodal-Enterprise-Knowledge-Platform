
import os
import re
import json

import requests

from app.rag.prompts import (
    SYSTEM_PROMPT,
    RESPONSE_SCHEMA,
    build_user_prompt
)


VALID_STATUSES = {
    "ANSWERED",
    "PARTIAL",
    "INSUFFICIENT_EVIDENCE"
}


def insufficient_response():

    return {
        "answer": (
            "The available enterprise documents "
            "do not contain sufficient evidence "
            "to answer this question."
        ),
        "status": "INSUFFICIENT_EVIDENCE",
        "citations": []
    }



def validate_response(response, sources):
    if not isinstance(response, dict):
        raise ValueError("Response must be a dictionary")

    status = response.get("status")
    answer = response.get("answer")
    citations = response.get("citations")

    allowed_statuses = {
        "ANSWERED",
        "PARTIAL",
        "INSUFFICIENT_EVIDENCE",
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid response status")

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Invalid answer")

    if not isinstance(citations, list):
        raise ValueError("Citations must be a list")

    if not all(isinstance(c, str) for c in citations):
        raise ValueError("Invalid citation format")

    # Normalize abstention before inline citation validation.
    # The original LLM answer is discarded completely.
    if status == "INSUFFICIENT_EVIDENCE":
        if citations:
            raise ValueError(
                "Insufficient evidence must not declare citations"
            )

        return insufficient_response()

    # Strict validation for factual and partial answers.
    allowed_ids = {
        source["citation_id"]
        for source in sources
    }

    inline_ids = set(
        re.findall(r"\[(S\d+)\]", answer)
    )

    declared_ids = set(citations)

    if not (inline_ids | declared_ids).issubset(allowed_ids):
        raise ValueError("Unknown citation identifier")

    if not inline_ids:
        raise ValueError("Answer must contain citations")

    if inline_ids != declared_ids:
        raise ValueError("Citation mismatch")

    return {
        "answer": answer.strip(),
        "status": status,
        "citations": list(dict.fromkeys(citations)),
    }



def generate_answer(
    query,
    context,
    sources,
    timeout=300
):

    if not sources:
        return insufficient_response()

    model = os.getenv(
        "NEXUS_LLM_MODEL",
        "qwen3:4b"
    )

    base_url = os.getenv(
        "OLLAMA_URL",
        "http://localhost:11434"
    ).rstrip("/")

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": build_user_prompt(
                    query,
                    context
                )
            }
        ],
        "stream": False,
        "think": False,
        "format": RESPONSE_SCHEMA,
        "options": {
            "temperature": 0,
            "num_ctx": 8192,
            "num_predict": 700
        },
        "keep_alive": "5m"
    }

    last_error = None

    for attempt in range(2):

        try:

            response = requests.post(
                f"{base_url}/api/chat",
                json=payload,
                timeout=timeout
            )

            response.raise_for_status()

            content = response.json()[
                "message"
            ]["content"]

            parsed = json.loads(content)

            if os.getenv("NEXUS_DEBUG", "false").lower() == "true":
                
                print(json.dumps(
                    parsed,
                    indent=2,
                    ensure_ascii=False
                ))

            validated = validate_response(
                parsed,
                sources
            )

            return {
                **validated,
                "model": model,
                "generation_attempts": attempt + 1
            }

        except requests.RequestException as error:

            raise RuntimeError(
                f"Ollama request failed: {error}"
            ) from error

        except (
            ValueError,
            KeyError,
            TypeError
        ) as error:

            last_error = str(error)

            allowed_ids = [
                source["citation_id"]
                for source in sources
            ]

            payload["messages"].append({
                "role": "user",
                "content": (
                    f"Your response failed validation: {last_error}. "
                    f"Allowed citation identifiers: {allowed_ids}. "
                    "Every factual answer must contain inline citations "
                    "such as [S1] inside the answer string. "
                    "The citations array must contain exactly the same "
                    "identifiers without brackets. "
                    "Use only identifiers supported by the evidence. "
                    "Return the corrected JSON object."
                )
            })

    return {
        "answer": (
            "A valid evidence-grounded response "
            "could not be generated."
        ),
        "status": "GENERATION_FAILED",
        "citations": [],
        "model": model,
        "error": last_error
    }
