
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split  

DATASET_PATH = Path(
    "data/datasets/enterprise_documents.csv"
)

REQUIRED_COLUMNS = {
    "document_id",
    "text",
    "department",
    "topic_group",
}


def load_dataset(path=DATASET_PATH):
    dataframe = pd.read_csv(path)

    missing_columns = (
        REQUIRED_COLUMNS - set(dataframe.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if dataframe[list(REQUIRED_COLUMNS)].isnull().any().any():
        raise ValueError("Dataset contains missing values")

    if dataframe["document_id"].duplicated().any():
        raise ValueError("Duplicate document IDs detected")

    if dataframe["text"].duplicated().any():
        raise ValueError("Duplicate texts detected")

    group_labels = dataframe.groupby(
        "topic_group"
    )["department"].nunique()

    if (group_labels > 1).any():
        raise ValueError(
            "A topic group belongs to multiple departments"
        )

    return dataframe


def split_dataset(dataframe, random_state=42):
    groups = dataframe[
        ["topic_group", "department"]
    ].drop_duplicates()

    train_groups, remaining_groups = train_test_split(
        groups,
        test_size=0.4,
        random_state=random_state,
        stratify=groups["department"],
    )

    validation_groups, test_groups = train_test_split(
        remaining_groups,
        test_size=0.5,
        random_state=random_state,
        stratify=remaining_groups["department"],
    )

    train = dataframe[
        dataframe["topic_group"].isin(
            train_groups["topic_group"]
        )
    ].copy()

    validation = dataframe[
        dataframe["topic_group"].isin(
            validation_groups["topic_group"]
        )
    ].copy()

    test = dataframe[
        dataframe["topic_group"].isin(
            test_groups["topic_group"]
        )
    ].copy()

    verify_no_leakage(train, validation, test)

    return train, validation, test


def verify_no_leakage(train, validation, test):
    train_groups = set(train["topic_group"])
    validation_groups = set(validation["topic_group"])
    test_groups = set(test["topic_group"])

    if (
        train_groups & validation_groups
        or train_groups & test_groups
        or validation_groups & test_groups
    ):
        raise ValueError("Topic leakage detected")

    return True
