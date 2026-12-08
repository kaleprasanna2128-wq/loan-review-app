import json
from http.server import ThreadingHTTPServer
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from api.predict import handler


class PublicPredictionApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/api/predict"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_prediction_succeeds_without_authorization_header(self):
        payload = {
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
        request = Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request, timeout=5) as response:
            result = json.load(response)

        self.assertEqual(response.status, 200)
        self.assertIn(result["signal"], {"Yes", "No"})

    def test_invalid_payload_still_returns_a_client_error(self):
        request = Request(
            self.url,
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=5)

        self.assertEqual(error.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
