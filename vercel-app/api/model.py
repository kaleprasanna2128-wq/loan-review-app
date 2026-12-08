import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any


MODEL_PATH = Path(__file__).resolve().parent.parent / "loan_approval_model.json"

NUMERIC_BOUNDS = {
    "Applicant_Income": (0, None, False),
    "Coapplicant_Income": (0, None, False),
    "Age": (18, 100, True),
    "Dependents": (0, 20, True),
    "Credit_Score": (0, 1000, True),
    "Existing_Loans": (0, 100, True),
    "DTI_Ratio": (0, 1, False),
    "Savings": (0, None, False),
    "Collateral_Value": (0, None, False),
    "Loan_Amount": (0, None, False),
    "Loan_Term": (1, 360, True),
}

CATEGORY_OPTIONS = {
    "Employment_Status": {
        "Not provided",
        "Contract",
        "Salaried",
        "Self-employed",
        "Unemployed",
    },
    "Marital_Status": {"Not provided", "Married", "Single"},
    "Loan_Purpose": {
        "Not provided",
        "Business",
        "Car",
        "Education",
        "Home",
        "Personal",
    },
    "Property_Area": {"Not provided", "Rural", "Semiurban", "Urban"},
    "Education_Level": {"Not provided", "Graduate", "Not Graduate"},
    "Employer_Category": {
        "Not provided",
        "Business",
        "Government",
        "MNC",
        "Private",
        "Unemployed",
    },
}

FEATURE_NAMES = (
    "Applicant_Income",
    "Coapplicant_Income",
    "Employment_Status",
    "Age",
    "Marital_Status",
    "Dependents",
    "Credit_Score",
    "Existing_Loans",
    "DTI_Ratio",
    "Savings",
    "Collateral_Value",
    "Loan_Amount",
    "Loan_Term",
    "Loan_Purpose",
    "Property_Area",
    "Education_Level",
    "Employer_Category",
)


class InputValidationError(ValueError):
    pass


@lru_cache(maxsize=1)
def load_model() -> dict[str, Any]:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")
    with MODEL_PATH.open(encoding="utf-8") as model_file:
        return json.load(model_file)


def build_feature_vector(payload: Any) -> list[float]:
    if not isinstance(payload, dict) or set(payload) != set(FEATURE_NAMES):
        raise InputValidationError("Input fields are missing or unexpected.")

    model = load_model()
    values: dict[str, float | str] = {}
    for name, (minimum, maximum, integer_only) in NUMERIC_BOUNDS.items():
        value = payload[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InputValidationError(f"{name} must be a number.")
        try:
            number = float(value)
        except OverflowError as error:
            raise InputValidationError(f"{name} must be finite.") from error
        if not math.isfinite(number):
            raise InputValidationError(f"{name} must be finite.")
        if number < minimum or (maximum is not None and number > maximum):
            raise InputValidationError(f"{name} is outside the allowed range.")
        if integer_only and not number.is_integer():
            raise InputValidationError(f"{name} must be a whole number.")
        values[name] = number

    for name, allowed_values in CATEGORY_OPTIONS.items():
        value = payload[name]
        if not isinstance(value, str) or value not in allowed_values:
            raise InputValidationError(f"{name} has an unsupported value.")
        values[name] = (
            model["categorical_imputer"][name]
            if value == "Not provided"
            else value
        )

    features = [float(values[name]) for name in model["numeric_features"]]
    for name in model["categorical_features"]:
        value = values[name]
        features.extend(
            1.0 if value == category else 0.0
            for category in model["categories"][name]
        )
    return features


def predict_loan(payload: Any) -> dict[str, str | float]:
    model = load_model()
    features = build_feature_vector(payload)
    class_scores = [0.0] * len(model["classes"])

    for tree in model["trees"]:
        node = 0
        while tree["feature"][node] >= 0:
            feature_index = tree["feature"][node]
            if features[feature_index] <= tree["threshold"][node]:
                node = tree["children_left"][node]
            else:
                node = tree["children_right"][node]

        leaf_scores = tree["values"][node]
        total = sum(leaf_scores)
        if total <= 0 or not math.isfinite(total):
            raise RuntimeError("The trained model contains an invalid leaf.")
        for index, score in enumerate(leaf_scores):
            class_scores[index] += score / total

    tree_count = len(model["trees"])
    if tree_count == 0:
        raise RuntimeError("The trained model contains no trees.")
    class_scores = [score / tree_count for score in class_scores]
    yes_index = model["classes"].index("Yes")
    prediction_index = max(range(len(class_scores)), key=class_scores.__getitem__)
    return {
        "signal": model["classes"][prediction_index],
        "yes_score": class_scores[yes_index],
    }
