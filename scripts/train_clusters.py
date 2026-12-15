
import json

from app.ml.dataset import (
    load_dataset,
    split_dataset,
)
from app.ml.clustering import train_clustering


def main():
    dataframe = load_dataset()

    train, _, _ = split_dataset(dataframe)

    print("=== K-MEANS TRAINING ===")

    summary = train_clustering(train)

    print("\n=== CLUSTERING SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
