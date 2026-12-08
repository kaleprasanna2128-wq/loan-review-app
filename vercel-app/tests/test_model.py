import importlib.util
from pathlib import Path
import unittest

from api.model import build_feature_vector, predict_loan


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
    def test_uses_the_exported_model_artifact(self):
        project_root = Path(__file__).resolve().parents[2]
        deployed_model = project_root / "vercel-app" / "loan_approval_model.json"

        self.assertTrue(deployed_model.is_file())
        self.assertGreater(deployed_model.stat().st_size, 0)

    def test_optional_categories_use_training_imputation_and_encoding(self):
        features = build_feature_vector(DEFAULT_APPLICANT)

        self.assertEqual(features[0], 10548)
        self.assertEqual(len(features), 32)
        self.assertEqual(sum(features[11:15]), 1)
        self.assertEqual(sum(features[15:17]), 1)
        self.assertEqual(sum(features[17:22]), 1)

    def test_rejects_out_of_range_numeric_inputs(self):
        applicant = {**DEFAULT_APPLICANT, "DTI_Ratio": 1.01}

        with self.assertRaises(ValueError):
            build_feature_vector(applicant)

    def test_rejects_unsupported_categories(self):
        applicant = {**DEFAULT_APPLICANT, "Loan_Purpose": "Unsupported"}

        with self.assertRaises(ValueError):
            build_feature_vector(applicant)

    def test_model_returns_only_advisory_signal_and_score(self):
        result = predict_loan(DEFAULT_APPLICANT)

        self.assertIn(result["signal"], {"Yes", "No"})
        self.assertGreaterEqual(result["yes_score"], 0)
        self.assertLessEqual(result["yes_score"], 1)

    def test_rejects_integers_that_overflow_float_conversion(self):
        applicant = {**DEFAULT_APPLICANT, "Applicant_Income": 10**400}

        with self.assertRaisesRegex(ValueError, "must be finite"):
            build_feature_vector(applicant)

    @unittest.skipUnless(
        importlib.util.find_spec("joblib") and importlib.util.find_spec("pandas"),
        "Reference model dependencies are not installed.",
    )
    def test_predictions_match_the_original_sklearn_pipeline(self):
        import joblib
        import pandas as pd

        project_root = Path(__file__).resolve().parents[2]
        reference = joblib.load(project_root / "loan_approval_model.joblib")
        applicants = [
            DEFAULT_APPLICANT,
            {
                **DEFAULT_APPLICANT,
                "Applicant_Income": 0,
                "Coapplicant_Income": 0,
                "Employment_Status": "Unemployed",
                "Age": 18,
                "Marital_Status": "Single",
                "Dependents": 0,
                "Credit_Score": 0,
                "Existing_Loans": 0,
                "DTI_Ratio": 0,
                "Savings": 0,
                "Collateral_Value": 0,
                "Loan_Amount": 0,
                "Loan_Term": 1,
                "Loan_Purpose": "Personal",
                "Property_Area": "Rural",
                "Education_Level": "Not Graduate",
                "Employer_Category": "Unemployed",
            },
            {
                **DEFAULT_APPLICANT,
                "Applicant_Income": 50000,
                "Coapplicant_Income": 25000,
                "Employment_Status": "Salaried",
                "Age": 60,
                "Marital_Status": "Married",
                "Dependents": 3,
                "Credit_Score": 900,
                "Existing_Loans": 1,
                "DTI_Ratio": 0.2,
                "Savings": 100000,
                "Collateral_Value": 200000,
                "Loan_Amount": 10000,
                "Loan_Term": 24,
                "Loan_Purpose": "Home",
                "Property_Area": "Urban",
                "Education_Level": "Graduate",
                "Employer_Category": "Government",
            },
        ]

        for applicant in applicants:
            with self.subTest(applicant=applicant):
                source_features = {
                    name: (
                        float("nan")
                        if applicant[name] == "Not provided"
                        and isinstance(applicant[name], str)
                        else applicant[name]
                    )
                    for name in reference.feature_names_in_
                }
                source_frame = pd.DataFrame([source_features])
                expected_signal = str(reference.predict(source_frame)[0])
                expected_score = reference.predict_proba(source_frame)[0][
                    list(reference.named_steps["classifier"].classes_).index("Yes")
                ]
                actual = predict_loan(applicant)

                self.assertEqual(actual["signal"], expected_signal)
                self.assertAlmostEqual(actual["yes_score"], expected_score, places=12)


if __name__ == "__main__":
    unittest.main()
