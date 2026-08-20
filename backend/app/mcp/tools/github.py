from app.mcp.base import BaseMCPTool
from app.services.github_service import github_service


class GitHubTool(BaseMCPTool):
    """
    GitHub MCP Tool.
    """

    @property
    def name(self) -> str:
        return "github"

    @property
    def description(self) -> str:
        return "Interact with GitHub."

    async def execute(self, **kwargs):

        operation = kwargs.get("operation", "profile")

        if operation == "profile":

            user = await github_service.get_user()

            return {
                "success": True,
                "result": (
                    f"GitHub Profile\n\n"
                    f"Username: {user['login']}\n"
                    f"Name: {user.get('name')}\n"
                    f"Public Repositories: {user.get('public_repos')}\n"
                    f"Followers: {user.get('followers')}\n"
                    f"Following: {user.get('following')}"
                ),
            }

        elif operation == "repositories":

            repos = await github_service.get_repositories()

            if not repos:
                return {
                    "success": True,
                    "result": "No repositories found.",
                }

            result = "Repositories:\n\n"

            for repo in repos:
                result += f"• {repo['name']}\n"

            return {
                "success": True,
                "result": result,
            }

        elif operation == "repository":

            repo_name = kwargs.get("repo_name")

            repo = await github_service.get_repository(repo_name)

            return {
                "success": True,
                "result": (
                    f"Repository: {repo['name']}\n\n"
                    f"Description: {repo.get('description')}\n"
                    f"Language: {repo.get('language')}\n"
                    f"Stars: {repo.get('stargazers_count')}\n"
                    f"Forks: {repo.get('forks_count')}"
                ),
            }

        return {
            "success": False,
            "error": "Unknown GitHub operation.",
        }