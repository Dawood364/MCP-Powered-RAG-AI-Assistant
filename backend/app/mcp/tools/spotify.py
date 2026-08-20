
from typing import Any

from app.mcp.base import BaseMCPTool
from app.services.spotify_service import spotify_service


class SpotifyTool(BaseMCPTool):
    """
    MCP tool for Spotify operations.
    """

    name = "spotify"

    async def execute(
        self,
        operation: str = "profile",
        query: str | None = None,
        playlist_id: str | None = None,
    ) -> Any:
        """
        Execute a Spotify operation.
        """

        # --------------------------------
        # Profile
        # --------------------------------
        if operation == "profile":
            profile = await spotify_service.get_profile()

            return {
                "success": True,
                "result": {
                    "display_name": profile.get("display_name"),
                    "email": profile.get("email"),
                    "country": profile.get("country"),
                    "product": profile.get("product"),
                    "spotify_url": (
                        profile.get("external_urls", {})
                        .get("spotify")
                    ),
                },
            }

        # --------------------------------
        # Playlists
        # --------------------------------
        if operation == "playlists":
            data = await spotify_service.get_playlists()

            playlists = []

            for item in data.get("items", []):
                playlists.append({
                    "id": item.get("id"),
                    "name": item.get("name"),
                    "description": item.get("description"),
                    "tracks": item.get("items", {}).get(
                        "total",
                        0,
                    ),
                    "spotify_url": (
                        item.get("external_urls", {})
                        .get("spotify")
                    ),
                })

            return {
                "success": True,
                "result": playlists,
            }

        # --------------------------------
        # Playlist Songs
        # --------------------------------
        if operation == "playlist_tracks":

            if not playlist_id:
                return {
                    "success": False,
                    "error": "playlist_id is required.",
                }

            data = await spotify_service.get_playlist_tracks(
                playlist_id=playlist_id,
            )

            tracks = []

            for item in data.get("items", []):
                track = item.get("track")

                if not track:
                    continue

                artists = [
                    artist.get("name")
                    for artist in track.get("artists", [])
                ]

                tracks.append({
                    "id": track.get("id"),
                    "name": track.get("name"),
                    "artists": artists,
                    "album": (
                        track.get("album", {})
                        .get("name")
                    ),
                    "spotify_url": (
                        track.get("external_urls", {})
                        .get("spotify")
                    ),
                })

            return {
                "success": True,
                "result": tracks,
            }

        # --------------------------------
        # Liked Songs
        # --------------------------------
        if operation == "liked":
            data = await spotify_service.get_liked_tracks()

            tracks = []

            for item in data.get("items", []):
                track = item.get("track")

                if not track:
                    continue

                artists = [
                    artist.get("name")
                    for artist in track.get("artists", [])
                ]

                tracks.append({
                    "id": track.get("id"),
                    "name": track.get("name"),
                    "artists": artists,
                    "album": (
                        track.get("album", {})
                        .get("name")
                    ),
                    "spotify_url": (
                        track.get("external_urls", {})
                        .get("spotify")
                    ),
                })

            return {
                "success": True,
                "result": tracks,
            }

        # --------------------------------
        # Search
        # --------------------------------
        if operation == "search":

            if not query:
                return {
                    "success": False,
                    "error": "Search query is required.",
                }

            data = await spotify_service.search(
                query=query,
                search_type="track",
            )

            tracks_data = data.get(
                "tracks",
                {},
            )

            tracks = []

            for track in tracks_data.get(
                "items",
                [],
            ):
                artists = [
                    artist.get("name")
                    for artist in track.get("artists", [])
                ]

                tracks.append({
                    "id": track.get("id"),
                    "name": track.get("name"),
                    "artists": artists,
                    "album": (
                        track.get("album", {})
                        .get("name")
                    ),
                    "spotify_url": (
                        track.get("external_urls", {})
                        .get("spotify")
                    ),
                })

            return {
                "success": True,
                "result": tracks,
            }

        # --------------------------------
        # Play Song By Name
        # --------------------------------
        if operation == "play_song":

            if not query or not query.strip():
                return {
                    "success": False,
                    "error": "Song name is required.",
                }

            result = await spotify_service.play_song(
                song_name=query.strip(),
            )

            return {
                "success": True,
                "result": result.get("track"),
            }

        # --------------------------------
        # Resume Playback
        # --------------------------------
        if operation == "play":

            await spotify_service.play()

            return {
                "success": True,
                "result": "Playback resumed.",
            }

        # --------------------------------
        # Pause Playback
        # --------------------------------
        if operation == "pause":

            await spotify_service.pause()

            return {
                "success": True,
                "result": "Playback paused.",
            }

        # --------------------------------
        # Next Track
        # --------------------------------
        if operation == "next":

            await spotify_service.next_track()

            return {
                "success": True,
                "result": "Skipped to the next track.",
            }

        # --------------------------------
        # Previous Track
        # --------------------------------
        if operation == "previous":

            await spotify_service.previous_track()

            return {
                "success": True,
                "result": "Moved to the previous track.",
            }

        # --------------------------------
        # Unknown operation
        # --------------------------------
        return {
            "success": False,
            "error": (
                f"Unknown Spotify operation: "
                f"{operation}"
            ),
        }
