from pathlib import Path
from urllib.parse import urlencode
import json
import re

import httpx

from app.core.config import settings


class SpotifyService:
    """
    Handles Spotify authentication and Spotify Web API operations.
    """

    AUTH_URL = "https://accounts.spotify.com/authorize"
    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_URL = "https://api.spotify.com/v1"

    SCOPES = [
        "user-read-private",
        "user-read-email",
        "playlist-read-private",
        "playlist-read-collaborative",
        "user-library-read",

        # Playback scopes
        "user-read-playback-state",
        "user-modify-playback-state",
    ]

    def __init__(self):
        self.token_path = Path("spotify_token.json")
        self.access_token: str | None = None
        self.refresh_token: str | None = None

        self.load_tokens()

    # ==================================================
    # Token Storage
    # ==================================================

    def load_tokens(self):
        """
        Load saved Spotify tokens if they exist.
        """

        if not self.token_path.exists():
            return

        try:
            data = self.token_path.read_text()
            tokens = json.loads(data)

            self.access_token = tokens.get("access_token")
            self.refresh_token = tokens.get("refresh_token")

        except Exception:
            self.access_token = None
            self.refresh_token = None

    def save_tokens(self, data: dict):
        """
        Save Spotify tokens locally.
        """

        self.access_token = data.get("access_token")

        if data.get("refresh_token"):
            self.refresh_token = data.get("refresh_token")

        token_data = {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_in": data.get("expires_in"),
            "token_type": data.get("token_type"),
            "scope": data.get("scope"),
        }

        self.token_path.write_text(
            json.dumps(token_data, indent=2)
        )

    # ==================================================
    # Authentication
    # ==================================================

    def get_authorization_url(self) -> str:
        """
        Create Spotify authorization URL.
        """

        params = {
            "client_id": settings.SPOTIFY_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
            "scope": " ".join(self.SCOPES),
        }

        return f"{self.AUTH_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> dict:
        """
        Exchange Spotify authorization code for tokens.
        """

        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                self.TOKEN_URL,
                data=data,
                auth=(
                    settings.SPOTIFY_CLIENT_ID,
                    settings.SPOTIFY_CLIENT_SECRET,
                ),
            )

        response.raise_for_status()

        result = response.json()

        self.save_tokens(result)

        return result

    # ==================================================
    # Refresh Token
    # ==================================================

    async def refresh_access_token(self) -> str:
        """
        Refresh the Spotify access token.
        """

        if not self.refresh_token:
            raise RuntimeError(
                "Spotify is not authenticated. "
                "Please authorize the application first."
            )

        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                self.TOKEN_URL,
                data=data,
                auth=(
                    settings.SPOTIFY_CLIENT_ID,
                    settings.SPOTIFY_CLIENT_SECRET,
                ),
            )

        response.raise_for_status()

        result = response.json()

        self.save_tokens(result)

        return self.access_token

    # ==================================================
    # API Request
    # ==================================================

    async def _request(
        self,
        method: str,
        endpoint: str,
        **kwargs,
    ) -> dict:
        """
        Make an authenticated Spotify API request.
        """

        if not self.access_token:
            raise RuntimeError(
                "Spotify is not authenticated. "
                "Please authorize the application first."
            )

        headers = kwargs.pop("headers", {})

        headers["Authorization"] = (
            f"Bearer {self.access_token}"
        )

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(
                method,
                f"{self.API_URL}{endpoint}",
                headers=headers,
                **kwargs,
            )

        # Access token expired
        if response.status_code == 401:
            await self.refresh_access_token()

            headers["Authorization"] = (
                f"Bearer {self.access_token}"
            )

            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.request(
                    method,
                    f"{self.API_URL}{endpoint}",
                    headers=headers,
                    **kwargs,
                )

        response.raise_for_status()

        # Spotify returns 204 for successful playback commands.
        if response.status_code == 204:
            return {}

        return response.json()

    # ==================================================
    # Profile
    # ==================================================

    async def get_profile(self) -> dict:
        """
        Get the authenticated Spotify user's profile.
        """

        return await self._request(
            "GET",
            "/me",
        )

    # ==================================================
    # Playlists
    # ==================================================

    async def get_playlists(
        self,
        limit: int = 20,
    ) -> dict:
        """
        Get the current user's playlists.
        """

        return await self._request(
            "GET",
            "/me/playlists",
            params={
                "limit": limit,
            },
        )

    # ==================================================
    # Playlist Songs
    # ==================================================

    async def get_playlist_tracks(
        self,
        playlist_id: str,
        limit: int = 50,
    ) -> dict:
        """
        Get tracks from a Spotify playlist.
        """

        return await self._request(
            "GET",
            f"/playlists/{playlist_id}/items",
            params={
                "limit": limit,
            },
        )

    # ==================================================
    # Liked Songs
    # ==================================================

    async def get_liked_tracks(
        self,
        limit: int = 20,
    ) -> dict:
        """
        Get the user's saved/liked Spotify tracks.
        """

        return await self._request(
            "GET",
            "/me/tracks",
            params={
                "limit": limit,
            },
        )

    # ==================================================
    # Search
    # ==================================================

    async def search(
        self,
        query: str,
        search_type: str = "track",
        limit: int = 10,
    ) -> dict:
        """
        Search Spotify.
        """

        return await self._request(
            "GET",
            "/search",
            params={
                "q": query,
                "type": search_type,
                "limit": limit,
            },
        )

    # ==================================================
    # Playback Devices
    # ==================================================

    async def get_devices(self) -> dict:
        """
        Get available Spotify playback devices.

        Spotify may have multiple devices:
        - Windows desktop
        - Android phone
        - Web player
        - Smart TV
        - etc.
        """

        return await self._request(
            "GET",
            "/me/player/devices",
        )

    async def get_best_device(self) -> dict:
        """
        Find the best available Spotify device.

        Priority:
        1. Currently active device
        2. Spotify desktop application
        3. Web player
        4. Mobile
        5. Any available device

        Raises:
            RuntimeError if no device is available.
        """

        data = await self.get_devices()

        devices = data.get("devices", [])

        if not devices:
            raise RuntimeError(
                "No Spotify playback device is available. "
                "Please open Spotify on your computer or phone "
                "and try again."
            )

        # ------------------------------------------
        # 1. Prefer active device
        # ------------------------------------------

        for device in devices:
            if device.get("is_active"):
                return device

        # ------------------------------------------
        # 2. Prefer desktop
        # ------------------------------------------

        preferred_types = [
            "Computer",
            "Web Player",
            "Smartphone",
            "Speaker",
            "TV",
        ]

        for preferred_type in preferred_types:
            for device in devices:
                if device.get("type") == preferred_type:
                    return device

        # ------------------------------------------
        # 3. Fallback
        # ------------------------------------------

        return devices[0]

    # ==================================================
    # Playback State
    # ==================================================

    async def get_playback_state(self) -> dict:
        """
        Get the user's current Spotify playback state.
        """

        return await self._request(
            "GET",
            "/me/player",
        )

    # ==================================================
    # Resume Playback
    # ==================================================

    async def play(self) -> dict:
        """
        Resume playback on the best available device.
        """

        device = await self.get_best_device()

        device_id = device.get("id")

        params = {}

        if device_id:
            params["device_id"] = device_id

        return await self._request(
            "PUT",
            "/me/player/play",
            params=params,
        )

    # ==================================================
    # Play Specific Track
    # ==================================================

    async def play_track(
        self,
        track_uri: str,
    ) -> dict:
        """
        Start playback of a specific Spotify track.

        Automatically finds an available Spotify device.
        """

        if not track_uri:
            raise ValueError(
                "Spotify track URI cannot be empty."
            )

        # ------------------------------------------
        # Find a device first
        # ------------------------------------------

        device = await self.get_best_device()

        device_id = device.get("id")

        if not device_id:
            raise RuntimeError(
                "Spotify found a playback device, "
                "but the device has no ID."
            )

        # ------------------------------------------
        # Start playback on that device
        # ------------------------------------------

        return await self._request(
            "PUT",
            "/me/player/play",
            params={
                "device_id": device_id,
            },
            json={
                "uris": [track_uri],
            },
        )

    # ==================================================
    # Track Matching
    # ==================================================

    @staticmethod
    def _normalize_text(value: str) -> str:
        """
        Normalize text for Spotify search matching.
        """

        value = value.lower().strip()

        value = re.sub(
            r"[^a-z0-9\s]",
            " ",
            value,
        )

        value = re.sub(
            r"\s+",
            " ",
            value,
        )

        return value.strip()

    @classmethod
    def _score_track(
        cls,
        requested_name: str,
        track: dict,
    ) -> int:
        """
        Score how well a Spotify track matches
        the requested song name.

        Higher score = better match.
        """

        requested = cls._normalize_text(
            requested_name
        )

        track_name = cls._normalize_text(
            track.get("name", "")
        )

        if not requested or not track_name:
            return 0

        score = 0

        # ------------------------------------------
        # Exact title match
        # ------------------------------------------

        if track_name == requested:
            score += 100

        # ------------------------------------------
        # Exact requested phrase in title
        # ------------------------------------------

        elif requested in track_name:
            score += 70

        # ------------------------------------------
        # Title contained inside request
        # ------------------------------------------

        elif track_name in requested:
            score += 50

        # ------------------------------------------
        # Word matching
        # ------------------------------------------

        requested_words = set(requested.split())
        track_words = set(track_name.split())

        common_words = requested_words.intersection(
            track_words
        )

        score += len(common_words) * 15

        # ------------------------------------------
        # Penalize obvious remix/live/version results
        # when the user requested a simple title.
        # ------------------------------------------

        special_words = {
            "remix",
            "live",
            "acoustic",
            "sped",
            "slowed",
            "instrumental",
            "cover",
            "karaoke",
        }

        if (
            not any(
                word in requested_words
                for word in special_words
            )
            and any(
                word in track_words
                for word in special_words
            )
        ):
            score -= 20

        return score

    # ==================================================
    # Search + Play Track
    # ==================================================

    async def play_song(
        self,
        song_name: str,
    ) -> dict:
        """
        Search Spotify for a song and play the best
        matching result.

        Unlike the previous implementation, this does
        NOT blindly play the first Spotify result.
        """

        if not song_name or not song_name.strip():
            raise ValueError(
                "Song name cannot be empty."
            )

        requested_name = song_name.strip()

        # ------------------------------------------
        # Search multiple tracks
        # ------------------------------------------

        search_result = await self.search(
            query=requested_name,
            search_type="track",
            limit=10,
        )

        tracks_data = search_result.get(
            "tracks",
            {},
        )

        items = tracks_data.get(
            "items",
            [],
        )

        if not items:
            raise RuntimeError(
                f"Could not find a Spotify track for "
                f"'{requested_name}'."
            )

        # ------------------------------------------
        # Score every result
        # ------------------------------------------

        scored_tracks = []

        for track in items:
            score = self._score_track(
                requested_name,
                track,
            )

            scored_tracks.append(
                (
                    score,
                    track,
                )
            )

        scored_tracks.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        best_score, best_track = scored_tracks[0]

        # ------------------------------------------
        # Require a reasonable match
        # ------------------------------------------

        if best_score < 50:
            raise RuntimeError(
                f"I couldn't find a confident Spotify "
                f"match for '{requested_name}'."
            )

        track_uri = best_track.get("uri")

        if not track_uri:
            raise RuntimeError(
                f"Spotify returned a track without a URI "
                f"for '{requested_name}'."
            )

        # ------------------------------------------
        # Play the selected track
        # ------------------------------------------

        await self.play_track(track_uri)

        return {
            "success": True,
            "track": {
                "id": best_track.get("id"),
                "name": best_track.get("name"),
                "uri": track_uri,
                "artists": [
                    artist.get("name")
                    for artist in best_track.get(
                        "artists",
                        [],
                    )
                ],
                "album": (
                    best_track.get(
                        "album",
                        {},
                    ).get("name")
                ),
            },
        }

    # ==================================================
    # Pause
    # ==================================================

    async def pause(self) -> dict:
        """
        Pause Spotify playback.
        """

        device = await self.get_best_device()

        device_id = device.get("id")

        params = {}

        if device_id:
            params["device_id"] = device_id

        return await self._request(
            "PUT",
            "/me/player/pause",
            params=params,
        )

    # ==================================================
    # Next Track
    # ==================================================

    async def next_track(self) -> dict:
        """
        Skip to the next Spotify track.
        """

        device = await self.get_best_device()

        device_id = device.get("id")

        params = {}

        if device_id:
            params["device_id"] = device_id

        return await self._request(
            "POST",
            "/me/player/next",
            params=params,
        )

    # ==================================================
    # Previous Track
    # ==================================================

    async def previous_track(self) -> dict:
        """
        Go back to the previous Spotify track.
        """

        device = await self.get_best_device()

        device_id = device.get("id")

        params = {}

        if device_id:
            params["device_id"] = device_id

        return await self._request(
            "POST",
            "/me/player/previous",
            params=params,
        )


spotify_service = SpotifyService()