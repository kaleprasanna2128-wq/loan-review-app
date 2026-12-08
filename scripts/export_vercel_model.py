import json
from pathlib import Path

import joblib


ROOT = Path(__file__).resolve().parents[1]
SOURCE_MODEL = ROOT / "loan_approval_model.joblib"
OUTPUT_MODEL = ROOT / "vercel-app" / "loan_approval_model.json"


def main() -> None:
    pipeline = joblib.load(SOURCE_MODEL)
    preprocessor = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]
    numeric = preprocessor.named_transformers_["numeric"]
    categorical = preprocessor.named_transformers_["categorical"]
    numeric_features = next(
        columns
        for name, _, columns in preprocessor.transformers_
        if name == "numeric"
    )
    categorical_features = next(
        columns
        for name, _, columns in preprocessor.transformers_
        if name == "categorical"
    )

    if [name for name, _ in numeric.steps] != ["imputer"]:
        raise ValueError("The Vercel exporter expects numeric imputation only.")
    if [name for name, _ in categorical.steps] != ["imputer", "onehot"]:
        raise ValueError(
            "The Vercel exporter expects categorical imputation and one-hot encoding."
        )

    encoder = categorical.named_steps["onehot"]
    if encoder.drop is not None:
        raise ValueError("The Vercel exporter does not support dropped categories.")

    data = {
        "numeric_features": list(numeric_features),
        "numeric_imputer": {
            name: float(value)
            for name, value in zip(
                numeric_features,
                numeric.named_steps["imputer"].statistics_,
            )
        },
        "categorical_features": list(categorical_features),
        "categorical_imputer": {
            name: str(value)
            for name, value in zip(
                categorical_features,
                categorical.named_steps["imputer"].statistics_,
            )
        },
        "categories": {
            name: [str(value) for value in categories]
            for name, categories in zip(categorical_features, encoder.categories_)
        },
        "classes": [str(value) for value in classifier.classes_],
        "trees": [],
    }

    for estimator in classifier.estimators_:
        tree = estimator.tree_
        data["trees"].append(
            {
                "children_left": tree.children_left.tolist(),
                "children_right": tree.children_right.tolist(),
                "feature": tree.feature.tolist(),
                "threshold": tree.threshold.tolist(),
                "values": [value[0].tolist() for value in tree.value],
            }
        )

    OUTPUT_MODEL.write_text(
        json.dumps(data, separators=(",", ":"), allow_nan=False),
        encoding="utf-8",
    )
    print(f"Exported {len(data['trees'])} trees to {OUTPUT_MODEL}")
    print(f"Model data size: {OUTPUT_MODEL.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
