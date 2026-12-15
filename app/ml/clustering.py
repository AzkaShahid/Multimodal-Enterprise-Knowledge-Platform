
from pathlib import Path
import json

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD

from sklearn.metrics import (
    silhouette_score,
    adjusted_rand_score,
    normalized_mutual_info_score,
)


MODEL_DIR = Path("models")
REPORT_DIR = Path("reports/ml")

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def train_clustering(dataframe):
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True,
    )

    features = vectorizer.fit_transform(
        dataframe["text"]
    )

    comparisons = []
    candidates = {}

    for k in range(2, 11):
        model = KMeans(
            n_clusters=k,
            random_state=42,
            n_init=10,
        )

        labels = model.fit_predict(features)

        score = silhouette_score(
            features,
            labels,
            metric="euclidean",
        )

        comparisons.append({
            "clusters": k,
            "silhouette_score": float(score),
            "inertia": float(model.inertia_),
        })

        candidates[k] = model

        print(
            f"K={k} | "
            f"Silhouette={score:.4f}"
        )

    comparison_df = pd.DataFrame(comparisons)

    best_row = comparison_df.loc[
        comparison_df["silhouette_score"].idxmax()
    ]

    best_k = int(best_row["clusters"])

    model = candidates[best_k]
    labels = model.labels_

    feature_names = vectorizer.get_feature_names_out()

    cluster_summaries = []

    for cluster_id in range(best_k):
        center = model.cluster_centers_[cluster_id]

        top_indices = center.argsort()[-8:][::-1]

        keywords = [
            str(feature_names[index])
            for index in top_indices
        ]

        members = dataframe.loc[
            labels == cluster_id
        ]

        distribution = {
            str(key): int(value)
            for key, value in members[
                "department"
            ].value_counts().items()
        }

        cluster_summaries.append({
            "cluster_id": cluster_id,
            "document_count": len(members),
            "top_keywords": keywords,
            "department_distribution": distribution,
        })

    # Labels are used only for post-training analysis.
    ari = adjusted_rand_score(
        dataframe["department"],
        labels,
    )

    nmi = normalized_mutual_info_score(
        dataframe["department"],
        labels,
    )

    summary = {
        "selected_k": best_k,
        "silhouette_score": float(
            best_row["silhouette_score"]
        ),
        "adjusted_rand_index": float(ari),
        "normalized_mutual_information": float(nmi),
        "total_documents": len(dataframe),
        "clusters": cluster_summaries,
    }

    joblib.dump(
        {
            "vectorizer": vectorizer,
            "model": model,
            "model_version": "1.0.0",
        },
        MODEL_DIR / "document_clusterer.joblib",
    )

    comparison_df.to_csv(
        REPORT_DIR / "clustering_comparison.csv",
        index=False,
    )

    assignments = dataframe[
        ["document_id", "department", "topic_group"]
    ].copy()

    assignments["cluster_id"] = labels

    assignments.to_csv(
        REPORT_DIR / "cluster_assignments.csv",
        index=False,
    )

    (REPORT_DIR / "clustering_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    # Reduce high-dimensional TF-IDF features
    # to two dimensions for visualization.
    reducer = TruncatedSVD(
        n_components=2,
        random_state=42,
    )

    coordinates = reducer.fit_transform(features)

    fig, ax = plt.subplots(figsize=(9, 6))

    scatter = ax.scatter(
        coordinates[:, 0],
        coordinates[:, 1],
        c=labels,
        cmap="tab10",
        alpha=0.7,
        s=25,
    )

    fig.colorbar(
        scatter,
        ax=ax,
        label="Cluster ID",
    )

    ax.set_title("Enterprise Document Clusters")
    ax.set_xlabel("SVD Component 1")
    ax.set_ylabel("SVD Component 2")

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / "document_clusters.png",
        dpi=150,
    )

    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.plot(
        comparison_df["clusters"],
        comparison_df["silhouette_score"],
        marker="o",
    )

    ax.set_xlabel("Number of clusters")
    ax.set_ylabel("Silhouette score")
    ax.set_title("K-means Cluster Evaluation")
    ax.set_xticks(range(2, 11))
    ax.grid(alpha=0.2)

    fig.tight_layout()

    fig.savefig(
        REPORT_DIR / "silhouette_comparison.png",
        dpi=150,
    )

    plt.close(fig)

    return summary
