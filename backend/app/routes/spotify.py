from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.services.spotify_service import spotify_service


router = APIRouter(
    prefix="/spotify",
    tags=["Spotify"],
)


@router.get("/login")
async def spotify_login():
    """
    Start Spotify OAuth authentication.
    """

    authorization_url = spotify_service.get_authorization_url()

    return RedirectResponse(
        url=authorization_url
    )


@router.get("/callback")
async def spotify_callback(code: str | None = None):
    """
    Spotify OAuth callback.
    """

    if not code:
        raise HTTPException(
            status_code=400,
            detail="Spotify authorization code was not provided.",
        )

    try:
        await spotify_service.exchange_code(code)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Spotify authentication failed: {exc}",
        )

    return {
        "success": True,
        "message": "Spotify authentication successful.",
    }


@router.get("/status")
async def spotify_status():
    """
    Check Spotify authentication status.
    """

    return {
        "authenticated": bool(
            spotify_service.access_token
        )
    }