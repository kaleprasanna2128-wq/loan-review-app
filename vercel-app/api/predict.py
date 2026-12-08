import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from json import JSONDecodeError

from api.auth import (
    AuthConfigurationError,
    AuthenticationError,
    AuthenticationUnavailable,
    verify_id_token,
)
from api.model import InputValidationError, predict_loan


MAX_BODY_SIZE = 16384


class handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        try:
            verify_id_token(self.headers.get("Authorization"))
        except AuthConfigurationError:
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "Microsoft Entra sign-in is not configured."},
            )
            return
        except AuthenticationUnavailable:
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "Microsoft sign-in verification is temporarily unavailable."},
            )
            return
        except AuthenticationError:
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Sign in to continue."})
            return

        try:
            body_size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body."})
            return
        if body_size <= 0 or body_size > MAX_BODY_SIZE:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body."})
            return

        try:
            payload = json.loads(self.rfile.read(body_size))
        except (JSONDecodeError, UnicodeDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body."})
            return

        try:
            result = predict_loan(payload)
        except InputValidationError as error:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return
        except FileNotFoundError:
            self.log_error("Trained model artifact is missing.")
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": "The estimate model is unavailable."},
            )
            return

        self._send_json(HTTPStatus.OK, result)

    def do_GET(self) -> None:
        self._send_json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "Method not allowed."})

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
