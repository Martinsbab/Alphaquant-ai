"""Token validation for protected API operations.

Token issuance is intentionally absent until identity storage and credential
verification are integrated. Signed tokens require a subject and explicit scopes.
"""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import HTTPException, Security, status
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from jose import JWTError, jwt
from pydantic import BaseModel

from alphaquant.config.settings import get_settings


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    scopes={
        "read": "Read trading account data.",
        "trade": "Submit paper trading orders.",
        "admin": "Control engine and system operations.",
    },
)


class TokenData(BaseModel):
    username: str
    scopes: list[str]


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Sign a token for a trusted identity service; this is not an API login."""
    settings = get_settings().security
    if not isinstance(data.get("sub"), str) or not data["sub"]:
        raise ValueError("Token subject is required")
    if not isinstance(data.get("scopes"), list):
        raise ValueError("Token scopes must be a list")
    claims = data.copy()
    claims["exp"] = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    claims["iss"] = "alphaquant"
    claims["aud"] = "alphaquant-api"
    return jwt.encode(
        claims, settings.secret_key.get_secret_value(), algorithm=settings.algorithm
    )


async def get_current_user(
    security_scopes: SecurityScopes,
    token: Annotated[str, Security(oauth2_scheme)],
) -> TokenData:
    """Verify signature, lifetime, audience, subject and required permissions."""
    challenge = "Bearer"
    if security_scopes.scopes:
        challenge += f' scope="{security_scopes.scope_str}"'
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": challenge},
    )
    settings = get_settings().security
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            issuer="alphaquant",
            audience="alphaquant-api",
            options={"require_exp": True, "require_sub": True},
        )
        username = payload.get("sub")
        scopes = payload.get("scopes")
        if not isinstance(username, str) or not username:
            raise unauthorized
        if not isinstance(scopes, list) or any(not isinstance(s, str) for s in scopes):
            raise unauthorized
    except JWTError as exc:
        raise unauthorized from exc

    if any(scope not in scopes for scope in security_scopes.scopes):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
            headers={"WWW-Authenticate": challenge},
        )
    return TokenData(username=username, scopes=scopes)
