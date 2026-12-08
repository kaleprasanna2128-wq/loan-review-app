import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


MODEL_PATH = Path(__file__).resolve().parent.parent / "loan_approval_model.joblib"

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
def load_model() -> Any:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


def build_feature_frame(payload: Any) -> pd.DataFrame:
    if not isinstance(payload, dict) or set(payload) != set(FEATURE_NAMES):
        raise InputValidationError("Input fields are missing or unexpected.")

    row: dict[str, Any] = {}
    for name, (minimum, maximum, integer_only) in NUMERIC_BOUNDS.items():
        value = payload[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InputValidationError(f"{name} must be a number.")
        if not math.isfinite(value):
            raise InputValidationError(f"{name} must be finite.")
        if value < minimum or (maximum is not None and value > maximum):
            raise InputValidationError(f"{name} is outside the allowed range.")
        if integer_only and not float(value).is_integer():
            raise InputValidationError(f"{name} must be a whole number.")
        row[name] = int(value) if integer_only else float(value)

    for name, allowed_values in CATEGORY_OPTIONS.items():
        value = payload[name]
        if not isinstance(value, str) or value not in allowed_values:
            raise InputValidationError(f"{name} has an unsupported value.")
        row[name] = np.nan if value == "Not provided" else value

    return pd.DataFrame([row], columns=FEATURE_NAMES)


def predict_loan(payload: Any) -> dict[str, str | float]:
    features = build_feature_frame(payload)
    model = load_model()
    prediction = str(model.predict(features)[0])
    classifier = model.named_steps["classifier"]
    classes = list(classifier.classes_)
    yes_index = classes.index("Yes")
    yes_score = float(model.predict_proba(features)[0, yes_index])
    return {"signal": prediction, "yes_score": yes_score}
