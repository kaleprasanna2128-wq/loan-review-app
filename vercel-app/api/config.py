import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler

from api.auth import AuthConfigurationError, get_auth_settings


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        try:
            tenant_id, client_id = get_auth_settings()
        except AuthConfigurationError:
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "Microsoft Entra sign-in is not configured."},
            )
            return

        self._send_json(
            HTTPStatus.OK,
            {"tenantId": tenant_id, "clientId": client_id},
        )

    def do_POST(self) -> None:
        self._send_json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "Method not allowed."})

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
