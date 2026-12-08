import os
import uuid
from functools import lru_cache

import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError, PyJWTError


class AuthConfigurationError(Exception):
    pass


class AuthenticationError(Exception):
    pass


class AuthenticationUnavailable(Exception):
    pass


def get_auth_settings() -> tuple[str, str]:
    tenant_id = os.getenv("MICROSOFT_TENANT_ID", "").strip()
    client_id = os.getenv("MICROSOFT_CLIENT_ID", "").strip()
    if not tenant_id or not client_id:
        raise AuthConfigurationError("Microsoft Entra settings are missing.")

    try:
        tenant_id = str(uuid.UUID(tenant_id))
        client_id = str(uuid.UUID(client_id))
    except ValueError as error:
        raise AuthConfigurationError("Microsoft Entra IDs are invalid.") from error

    return tenant_id, client_id


@lru_cache(maxsize=4)
def _get_jwks_client(tenant_id: str) -> PyJWKClient:
    return PyJWKClient(
        f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys",
        timeout=5,
    )


def verify_id_token(authorization: str | None) -> dict:
    tenant_id, client_id = get_auth_settings()
    if not authorization:
        raise AuthenticationError("Sign-in is required.")

    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token or len(token) > 16384:
        raise AuthenticationError("A valid sign-in token is required.")

    issuer = f"https://login.microsoftonline.com/{tenant_id}/v2.0"
    try:
        signing_key = _get_jwks_client(tenant_id).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=issuer,
            options={"require": ["exp", "iat", "aud", "iss", "tid"]},
            leeway=60,
        )
    except PyJWKClientConnectionError as error:
        raise AuthenticationUnavailable("Unable to verify Microsoft sign-in.") from error
    except (PyJWTError, PyJWKClientError) as error:
        raise AuthenticationError("The Microsoft sign-in token is invalid.") from error

    if str(claims.get("tid", "")).lower() != tenant_id.lower():
        raise AuthenticationError("The account is outside the configured tenant.")
    return claims
