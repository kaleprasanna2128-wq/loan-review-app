import hashlib
from pathlib import Path
import unittest

import pandas as pd

from api.model import build_feature_frame, predict_loan


DEFAULT_APPLICANT = {
    "Applicant_Income": 10548,
    "Coapplicant_Income": 5205.5,
    "Employment_Status": "Not provided",
    "Age": 40,
    "Marital_Status": "Not provided",
    "Dependents": 1,
    "Credit_Score": 678,
    "Existing_Loans": 2,
    "DTI_Ratio": 0.34,
    "Savings": 9880.5,
    "Collateral_Value": 24321,
    "Loan_Amount": 21210.5,
    "Loan_Term": 48,
    "Loan_Purpose": "Not provided",
    "Property_Area": "Not provided",
    "Education_Level": "Not provided",
    "Employer_Category": "Not provided",
}


class PredictionTests(unittest.TestCase):
    def test_vercel_model_matches_the_tracked_training_artifact(self):
        project_root = Path(__file__).resolve().parents[2]
        source_model = project_root / "loan_approval_model.joblib"
        deployed_model = project_root / "vercel-app" / "loan_approval_model.joblib"

        self.assertEqual(
            hashlib.sha256(source_model.read_bytes()).digest(),
            hashlib.sha256(deployed_model.read_bytes()).digest(),
        )

    def test_optional_categories_become_missing_values(self):
        features = build_feature_frame(DEFAULT_APPLICANT)

        self.assertTrue(pd.isna(features.loc[0, "Employment_Status"]))
        self.assertEqual(features.loc[0, "Applicant_Income"], 10548)

    def test_rejects_out_of_range_numeric_inputs(self):
        applicant = {**DEFAULT_APPLICANT, "DTI_Ratio": 1.01}

        with self.assertRaises(ValueError):
            build_feature_frame(applicant)

    def test_rejects_unsupported_categories(self):
        applicant = {**DEFAULT_APPLICANT, "Loan_Purpose": "Unsupported"}

        with self.assertRaises(ValueError):
            build_feature_frame(applicant)

    def test_model_returns_only_advisory_signal_and_score(self):
        result = predict_loan(DEFAULT_APPLICANT)

        self.assertIn(result["signal"], {"Yes", "No"})
        self.assertGreaterEqual(result["yes_score"], 0)
        self.assertLessEqual(result["yes_score"], 1)


if __name__ == "__main__":
    unittest.main()
