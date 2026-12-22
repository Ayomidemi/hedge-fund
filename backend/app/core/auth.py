import ssl
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import certifi
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.concurrency import run_in_threadpool
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError

from app.core.config import settings

_bearer = HTTPBearer(auto_error=False)
_jwks_client: PyJWKClient | None = None


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str | None
    full_name: str | None = None
    org_name: str | None = None
    role: str | None = None
    starting_capital: Decimal | None = None


def _get_jwks_client() -> PyJWKClient | None:
    global _jwks_client

    if not settings.supabase_url:
        return None

    if _jwks_client is None:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        _jwks_client = PyJWKClient(
            f"{settings.supabase_url}/auth/v1/.well-known/jwks.json",
            cache_keys=True,
            ssl_context=ssl_context,
        )

    return _jwks_client


def _decode_supabase_token(token: str) -> dict:
    if settings.hf_supabase_jwt_secret:
        try:
            return jwt.decode(
                token,
                settings.hf_supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired. Sign in again.",
            ) from exc
        except jwt.InvalidTokenError:
            pass

    jwks_client = _get_jwks_client()
    if jwks_client is not None:
        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=[signing_key.algorithm_name],
                audience="authenticated",
            )
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired. Sign in again.",
            ) from exc
        except jwt.InvalidTokenError:
            pass
        except PyJWKClientConnectionError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to verify authentication token. Try again shortly.",
            ) from exc

    if not settings.hf_supabase_jwt_secret and jwks_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase JWT verification is not configured.",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication token.",
    )


RETAIL_ONLY_ROLES = {"RETAIL_USER"}
CAPITAL_ROLES = {"CAPITAL_ANALYST", "CAPITAL_PM", "CAPITAL_RISK"}
ADMIN_ROLES = {"ADMIN"}
PEASE_PRODUCT_ROLES = RETAIL_ONLY_ROLES | CAPITAL_ROLES | ADMIN_ROLES


def _user_from_payload(payload: dict) -> AuthenticatedUser:
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing a user id.",
        )

    app_metadata = payload.get("app_metadata") or {}
    user_metadata = payload.get("user_metadata") or {}
    email = payload.get("email") or user_metadata.get("email")
    role = _pease_role_from_metadata(app_metadata, user_metadata, payload)
    full_name = user_metadata.get("full_name")
    org_name = user_metadata.get("org_name")
    starting_capital = _starting_capital_from_metadata(user_metadata)

    return AuthenticatedUser(
        id=str(user_id),
        email=str(email) if email else None,
        full_name=str(full_name) if full_name else None,
        org_name=str(org_name) if org_name else None,
        role=role,
        starting_capital=starting_capital,
    )


def _pease_role_from_metadata(
    app_metadata: dict, user_metadata: dict, payload: dict
) -> str | None:
    """Resolve Pease product role. Ignore Supabase JWT role=authenticated."""
    for metadata, allowed in (
        (app_metadata, PEASE_PRODUCT_ROLES),
        # Users can edit their own user_metadata, so it can never grant ADMIN.
        (user_metadata, PEASE_PRODUCT_ROLES - ADMIN_ROLES),
    ):
        for key in ("pease_role", "role"):
            normalized = _normalize_role_value(metadata.get(key))
            if normalized in allowed:
                return normalized
    jwt_role = _normalize_role_value(payload.get("role"))
    if jwt_role in PEASE_PRODUCT_ROLES:
        return jwt_role
    return None


def _normalize_role_value(value: object) -> str:
    return str(value or "").strip().upper()


def _starting_capital_from_metadata(metadata: dict) -> Decimal | None:
    value = metadata.get("starting_capital")
    if value is None or value == "":
        return None

    try:
        capital = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None

    minimum = Decimal("1000.00")
    if capital < minimum:
        return minimum
    return capital.quantize(Decimal("0.01"))


def authenticate_token(token: str) -> AuthenticatedUser:
    """Validate a raw JWT (used by the WebSocket handshake, where FastAPI's
    HTTP bearer dependency is unavailable). Raises HTTPException on failure."""
    if not settings.auth_enabled:
        return AuthenticatedUser(id="anonymous", email=None, role="anonymous")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    payload = _decode_supabase_token(token)
    return _user_from_payload(payload)


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthenticatedUser | None:
    if not settings.auth_enabled:
        return None

    if credentials is None or not credentials.credentials:
        return None

    payload = await run_in_threadpool(_decode_supabase_token, credentials.credentials)
    return _user_from_payload(payload)


async def require_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> AuthenticatedUser:
    if not settings.auth_enabled:
        return AuthenticatedUser(id="anonymous", email=None, role="anonymous")

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = await run_in_threadpool(_decode_supabase_token, credentials.credentials)
    return _user_from_payload(payload)


def _normalized_role(user: AuthenticatedUser) -> str:
    return _normalize_role_value(user.role)


def user_can_access_invest(user: AuthenticatedUser) -> bool:
    if not settings.auth_enabled:
        return True
    role = _normalized_role(user)
    if role in CAPITAL_ROLES:
        return False
    return True


def user_can_access_capital(user: AuthenticatedUser) -> bool:
    if not settings.auth_enabled:
        return True
    role = _normalized_role(user)
    if role == "ANONYMOUS":
        return True
    return role in ADMIN_ROLES or role in CAPITAL_ROLES


def user_can_switch_products(user: AuthenticatedUser) -> bool:
    return _normalized_role(user) in ADMIN_ROLES


async def require_invest_user(
    user: AuthenticatedUser = Depends(require_authenticated_user),
) -> AuthenticatedUser:
    if not user_can_access_invest(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account cannot access Pease Invest.",
        )
    return user


async def require_capital_user(
    user: AuthenticatedUser = Depends(require_authenticated_user),
) -> AuthenticatedUser:
    if not user_can_access_capital(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account cannot access Pease Capital.",
        )
    return user
