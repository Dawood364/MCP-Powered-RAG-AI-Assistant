import httpx

from app.core.config import settings


class GitHubService:
    """
    Service for communicating with the GitHub REST API.
    """

    def __init__(self):
        self.base_url = "https://api.github.com"

        self.headers = {
            "Authorization": f"Bearer {settings.GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
        }

    async def get_user(self) -> dict:
        """
        Get the authenticated GitHub user's profile.
        """

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}/user",
                headers=self.headers,
            )

        response.raise_for_status()

        return response.json()

    async def get_repositories(self) -> list:
        """
        Get the authenticated user's repositories.
        """

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}/user/repos",
                headers=self.headers,
            )

        response.raise_for_status()

        return response.json()

    async def get_repository(self, repo_name: str) -> dict:
        """
        Get details of a specific repository.
        """

        user = await self.get_user()

        username = user["login"]

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}/repos/{username}/{repo_name}",
                headers=self.headers,
            )

        response.raise_for_status()

        return response.json()


github_service = GitHubService()