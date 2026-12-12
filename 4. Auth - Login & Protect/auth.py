from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase_auth.errors import AuthApiError, AuthSessionMissingError, AuthError
from httpx import RequestError
from supabase_client import new_client


security = HTTPBearer(auto_error=False)


def verify_token(token):
    supabase = new_client()

    try:
        response = supabase.auth.get_user(token)

    except AuthSessionMissingError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    except AuthApiError as error:
        if error.status in (400, 401, 403, 404):
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )

        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable"
        )

    except (AuthError, RequestError):
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable"
        )

    if response is None or response.user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return response.user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Access token required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    if not token or any(char.isspace() for char in token):
        raise HTTPException(
            status_code=401,
            detail="Access token required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return verify_token(token)