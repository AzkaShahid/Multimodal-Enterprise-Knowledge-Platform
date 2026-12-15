
import re


def retrieval_metrics(
    results,
    expected_sources,
    k=3
):

    expected = set(expected_sources)

    if not expected:
        raise ValueError(
            "Retrieval metrics require relevant sources"
        )

    if k <= 0:
        raise ValueError("k must be positive")

    retrieved = [
        result["filename"]
        for result in results[:k]
    ]

    matched = expected.intersection(retrieved)

    reciprocal_rank = 0.0

    for rank, filename in enumerate(
        retrieved,
        start=1
    ):

        if filename in expected:

            reciprocal_rank = 1.0 / rank
            break

    return {
        "hit": int(bool(matched)),
        "recall": len(matched) / len(expected),
        "all_sources_found": int(
            expected.issubset(retrieved)
        ),
        "reciprocal_rank": reciprocal_rank
    }


def normalize_answer(text):

    text = text.lower()

    text = re.sub(
        r"(?<=\d),(?=\d)",
        "",
        text
    )

    return " ".join(text.split())


def expected_term_coverage(
    answer,
    expected_terms
):

    if not expected_terms:
        return None

    normalized = normalize_answer(answer)

    matched = []

    for term in expected_terms:

        term = normalize_answer(term)

        pattern = (
            r"(?<!\w)"
            + re.escape(term)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized):
            matched.append(term)

    return len(matched) / len(expected_terms)


def evaluate_answer(result, case):

    status = result.get("status")

    expected = set(
        case["expected_sources"]
    )

    cited = {
        source["filename"]
        for source in result.get("sources", [])
    }

    if not case["answerable"]:

        return {
            "status_correct": int(
                status == "INSUFFICIENT_EVIDENCE"
            ),
            "correct_abstention": int(
                status == "INSUFFICIENT_EVIDENCE"
            ),
            "term_coverage": None,
            "citation_source_recall": None
        }

    return {
        "status_correct": int(
            status == "ANSWERED"
        ),
        "correct_abstention": None,
        "term_coverage": expected_term_coverage(
            result.get("answer", ""),
            case["expected_terms"]
        ),
        "citation_source_recall": (
            len(expected.intersection(cited))
            / len(expected)
            if expected
            else None
        )
    }
