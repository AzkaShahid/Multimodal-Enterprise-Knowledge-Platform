
import argparse
import json

from app.rag.pipeline import answer_question


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("question")

    parser.add_argument(
        "--mode",
        choices=[
            "semantic",
            "hybrid",
            "reranked"
        ],
        default="reranked"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=8
    )

    parser.add_argument("--department")
    parser.add_argument("--filename")

    parser.add_argument(
        "--include-vision",
        action="store_true"
    )

    args = parser.parse_args()

    result = answer_question(
        query=args.question,
        retrieval_mode=args.mode,
        top_k=args.top_k,
        department=args.department,
        filename=args.filename,
        include_vision=args.include_vision
    )

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        )
    )


if __name__ == "__main__":
    main()
