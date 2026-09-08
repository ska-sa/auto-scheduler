import os
import secrets
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

load_dotenv()

router = APIRouter(prefix="/auth", tags=["authentication"])

REALM_NAME = os.getenv("REALM_NAME")
KEYCLOAK_URL = os.getenv("KEYCLOAK_URL").rstrip("/")
KEYCLOAK_REALM_URL = f"{KEYCLOAK_URL}/realms/{REALM_NAME}"
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
KEYCLOAK_REDIRECT_URL = os.getenv("KEYCLOAK_REDIRECT_URL")
FRONTEND_URL = os.getenv("FRONTEND_URL").rstrip("/")

def check_keycloak_settings() -> None:
    """
    Check if all required Keycloak settings are present. Raises an HTTPException if any are missing.

    Args:
        None

    Returns:
        None
    """
    missing_settings = [
        name
        for name, value in {
            "KEYCLOAK_URL": KEYCLOAK_URL,
            "REALM_NAME": REALM_NAME,
            "CLIENT_ID": CLIENT_ID,
            "CLIENT_SECRET": CLIENT_SECRET,
        }.items()
        if not value
    ]

    if missing_settings:
        raise HTTPException(
            status_code=500,
            detail=f"Missing Keycloak settings: {', '.join(missing_settings)}",
        )


@router.get("/login")
def login(request: Request):
    check_keycloak_settings()

    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state

    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": KEYCLOAK_REDIRECT_URL,
        "response_type": "code",
        "scope": "openid profile email",
        "state": state,
    }

    return RedirectResponse(
        f"{KEYCLOAK_REALM_URL}/protocol/openid-connect/auth?{urlencode(params)}"
    )


@router.get("/callback")
def callback(request: Request):
    check_keycloak_settings()
    print(f"Request query parameters: {request.query_params}")
    state = request.query_params.get("state", "")
    saved_state = request.session.pop("oauth_state", "")

    if not saved_state or not secrets.compare_digest(state, saved_state):
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    code = request.query_params.get("code")

    if not code:
        raise HTTPException(status_code=400, detail="Authentication failed")

    try:
        token_response = requests.post(
            f"{KEYCLOAK_REALM_URL}/protocol/openid-connect/token",
            data={
                "grant_type": "authorization_code",
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "redirect_uri": KEYCLOAK_REDIRECT_URL,
                "code": code,
            },
            timeout=10,
        )
        print(f"Token response status code: {token_response.status_code}")
        token_response.raise_for_status()

        access_token = token_response.json()["access_token"]
        user_response = requests.get(
            f"{KEYCLOAK_REALM_URL}/protocol/openid-connect/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        user_response.raise_for_status()
        keycloak_user = user_response.json()
        print(f"Keycloak user info: {keycloak_user}")
    except (requests.RequestException, KeyError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="Could not complete login with Keycloak",
        ) from error

    request.session["user"] = {
        "id": keycloak_user.get("sub"),
        "username": keycloak_user.get("preferred_username"),
        "email": keycloak_user.get("email"),
        "first_name": keycloak_user.get("given_name"),
        "last_name": keycloak_user.get("family_name"),
        "name": keycloak_user.get("name"),
    }

    return RedirectResponse(f"{FRONTEND_URL}/user/timetables")


@router.get("/me")
def me(request: Request):
    user = request.session.get("user")

    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return user


@router.get("/logout")
def logout(request: Request):
    request.session.clear()

    logout_params = {
        "client_id": CLIENT_ID,
        "post_logout_redirect_uri": FRONTEND_URL,
    }
    logout_url = (
        f"{KEYCLOAK_REALM_URL}/protocol/openid-connect/logout"
        f"?{urlencode(logout_params)}"
    )

    return RedirectResponse(logout_url)
