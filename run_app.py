import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent


def build_auth_secrets(
    tenant_id: str,
    client_id: str,
    client_secret: str,
    cookie_secret: str,
    redirect_uri: str,
) -> str:
    if not re.fullmatch(r"[A-Za-z0-9.-]+", tenant_id):
        raise ValueError("MICROSOFT_TENANT_ID must be a tenant ID or domain.")
    if len(cookie_secret) < 32:
        raise ValueError("STREAMLIT_COOKIE_SECRET must be at least 32 characters.")
    if not redirect_uri.startswith("https://"):
        raise ValueError("The production OIDC redirect URI must use HTTPS.")

    metadata_url = (
        f"https://login.microsoftonline.com/{tenant_id}/v2.0/"
        ".well-known/openid-configuration"
    )

    def quote(value: str) -> str:
        return json.dumps(value, ensure_ascii=True)

    return (
        f"MICROSOFT_TENANT_ID = {quote(tenant_id)}\n\n"
        "[auth]\n"
        f"redirect_uri = {quote(redirect_uri)}\n"
        f"cookie_secret = {quote(cookie_secret)}\n\n"
        "[auth.microsoft]\n"
        f"client_id = {quote(client_id)}\n"
        f"client_secret = {quote(client_secret)}\n"
        f"server_metadata_url = {quote(metadata_url)}\n"
    )


def configure_production_auth() -> None:
    required = (
        "MICROSOFT_TENANT_ID",
        "MICROSOFT_CLIENT_ID",
        "MICROSOFT_CLIENT_SECRET",
        "STREAMLIT_COOKIE_SECRET",
    )
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing required deployment environment variables: "
            + ", ".join(missing)
        )

    redirect_uri = os.getenv("STREAMLIT_REDIRECT_URI", "").strip()
    if not redirect_uri:
        external_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
        if external_url:
            redirect_uri = f"{external_url}/oauth2callback"
    if not redirect_uri:
        raise RuntimeError(
            "Set STREAMLIT_REDIRECT_URI or deploy with RENDER_EXTERNAL_URL."
        )

    secrets = build_auth_secrets(
        tenant_id=os.environ["MICROSOFT_TENANT_ID"],
        client_id=os.environ["MICROSOFT_CLIENT_ID"],
        client_secret=os.environ["MICROSOFT_CLIENT_SECRET"],
        cookie_secret=os.environ["STREAMLIT_COOKIE_SECRET"],
        redirect_uri=redirect_uri,
    )
    secrets_dir = APP_DIR / ".streamlit"
    secrets_dir.mkdir(exist_ok=True)
    secrets_path = secrets_dir / "secrets.toml"
    temporary_path = secrets_dir / "secrets.toml.tmp"
    temporary_path.write_text(secrets, encoding="utf-8")
    os.chmod(temporary_path, stat.S_IRUSR | stat.S_IWUSR)
    os.replace(temporary_path, secrets_path)
    os.chmod(secrets_path, stat.S_IRUSR | stat.S_IWUSR)


def main() -> int:
    app_env = os.getenv("APP_ENV", "development").lower()
    if app_env != "development":
        configure_production_auth()

    port = os.getenv("PORT", "8501")
    host = "127.0.0.1" if app_env == "development" else "0.0.0.0"
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "app.py",
        f"--server.address={host}",
        f"--server.port={port}",
        "--server.headless=true",
    ]
    environment = os.environ.copy()
    environment["APP_ENV"] = app_env
    return subprocess.call(command, cwd=APP_DIR, env=environment)


if __name__ == "__main__":
    raise SystemExit(main())
