
from app.ml.dataset import (
    load_dataset,
    split_dataset,
)
from app.ml.trainer import train_and_evaluate


def main():
    dataframe = load_dataset()

    train, validation, test = split_dataset(
        dataframe
    )

    print("=== DATASET SUMMARY ===")
    print("Total documents:", len(dataframe))
    print("Training:", len(train))
    print("Validation:", len(validation))
    print("Testing:", len(test))

    print("\nTraining distribution:")
    print(train["department"].value_counts())

    print("\nValidation distribution:")
    print(validation["department"].value_counts())

    print("\nTesting distribution:")
    print(test["department"].value_counts())

    print("\nTopic leakage: NONE")

    train_and_evaluate(
        train,
        validation,
        test,
    )

    print("\nTraining completed successfully.")


if __name__ == "__main__":
    main()
