import requests
from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .auth import get_user_from_access_token


bearer_scheme: HTTPBearer = HTTPBearer(
    auto_error=False,
    description="Keycloak access token",
)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
):
    user = request.session.get("user")

    if user:
        return user

    if credentials:
        try:
            return get_user_from_access_token(credentials.credentials)
        except (requests.RequestException, KeyError, ValueError):
            pass

    raise HTTPException(
        status_code=401,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


class RequireRole:
    """
    Requires a Keycloak client role for a FastAPI endpoint.

    Args:
        role (str): The role required to access the endpoint.
    """

    def __init__(self, role: str):
        self.role = role

    def __call__(self, user: dict = Depends(get_current_user)) -> dict:
        if self.role not in user.get("roles", []):
            raise HTTPException(
                status_code=403,
                detail=f"Missing required permission: {self.role}",
            )

        return user
