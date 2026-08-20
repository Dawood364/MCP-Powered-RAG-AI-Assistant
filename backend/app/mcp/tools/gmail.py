from app.mcp.base import BaseMCPTool
from app.services.gmail_service import gmail_service


class GmailTool(BaseMCPTool):
    """
    Gmail MCP Tool.

    Supported operations:

    - profile
    - stats
    - unread
    """

    @property
    def name(self) -> str:
        return "gmail"

    @property
    def description(self) -> str:
        return (
            "Interact with Gmail. "
            "Supports profile, email statistics, "
            "unread email count, and unread email details."
        )

    async def execute(self, **kwargs):

        operation = kwargs.get(
            "operation",
            "profile",
        )

        # Original user message.
        #
        # This is needed so the stats operation can know
        # whether the user asked for:
        #
        # - unread
        # - read
        # - total
        # - unread + read
        message = (
            kwargs.get(
                "message",
                "",
            )
            or ""
        ).lower().strip()

        # ========================================================
        # PROFILE
        # ========================================================

        if operation == "profile":

            try:

                profile = (
                    gmail_service.get_profile()
                )

                return {
                    "success": True,
                    "result": (
                        f"Gmail Profile\n\n"
                        f"Email: "
                        f"{profile['emailAddress']}\n"
                        f"Messages: "
                        f"{profile['messagesTotal']}\n"
                        f"Threads: "
                        f"{profile['threadsTotal']}"
                    ),
                }

            except Exception as exc:

                return {
                    "success": False,
                    "error": (
                        "Could not load Gmail profile: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }

        # ========================================================
        # STATS
        # ========================================================

        if operation == "stats":

            try:

                stats = (
                    gmail_service.get_email_stats()
                )

                total = int(
                    stats.get(
                        "total",
                        0,
                    )
                )

                unread = int(
                    stats.get(
                        "unread",
                        0,
                    )
                )

                read = int(
                    stats.get(
                        "read",
                        0,
                    )
                )

                # ------------------------------------------------
                # Determine exactly what the user asked.
                # ------------------------------------------------

                asks_unread = (
                    "unread" in message
                )

                # "read" is also contained inside "unread",
                # therefore explicitly exclude unread.
                asks_read = (
                    "read" in message
                    and "unread" not in message
                )

                asks_total = any(
                    phrase in message
                    for phrase in (
                        "how many email",
                        "how many emails",
                        "how many mail",
                        "how many mails",
                        "total email",
                        "total emails",
                        "number of email",
                        "number of emails",
                        "number of mail",
                        "number of mails",
                        "email count",
                        "emails count",
                        "mail count",
                    )
                )

                # ------------------------------------------------
                # UNREAD ONLY
                # ------------------------------------------------

                if asks_unread and not asks_read:

                    return {
                        "success": True,
                        "result": (
                            f"Unread emails: "
                            f"{unread}"
                        ),
                    }

                # ------------------------------------------------
                # READ ONLY
                # ------------------------------------------------

                if asks_read and not asks_unread:

                    return {
                        "success": True,
                        "result": (
                            f"Read emails: "
                            f"{read}"
                        ),
                    }

                # ------------------------------------------------
                # UNREAD + READ
                # ------------------------------------------------

                if asks_unread and asks_read:

                    return {
                        "success": True,
                        "result": (
                            f"Unread emails: "
                            f"{unread}\n"
                            f"Read emails: "
                            f"{read}"
                        ),
                    }

                # ------------------------------------------------
                # TOTAL ONLY
                # ------------------------------------------------

                if asks_total:

                    return {
                        "success": True,
                        "result": (
                            f"Total emails: "
                            f"{total}"
                        ),
                    }

                # ------------------------------------------------
                # FALLBACK
                # ------------------------------------------------

                return {
                    "success": True,
                    "result": (
                        f"Total emails: {total}\n"
                        f"Unread emails: {unread}\n"
                        f"Read emails: {read}"
                    ),
                }

            except Exception as exc:

                return {
                    "success": False,
                    "error": (
                        "Could not load Gmail statistics: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }

        # ========================================================
        # UNREAD
        # ========================================================

        if operation == "unread":

            try:

                unread_count = (
                    gmail_service.get_unread_count()
                )

                if unread_count == 0:

                    return {
                        "success": True,
                        "result": (
                            "Unread emails: 0\n\n"
                            "You have no unread emails."
                        ),
                    }

                # ------------------------------------------------
                # Get only first 10 details for display.
                #
                # The count is still the REAL total.
                # ------------------------------------------------

                emails = (
                    gmail_service.get_unread_email_details(
                        max_results=10
                    )
                )

                result = (
                    f"Unread emails: "
                    f"{unread_count}\n\n"
                    "Showing up to 10 unread emails:\n\n"
                )

                for i, email in enumerate(
                    emails,
                    start=1,
                ):

                    result += (
                        f"{i}. From: "
                        f"{email.get('from', '')}\n"
                        f"   Subject: "
                        f"{email.get('subject', '')}\n"
                    )

                    if email.get("date"):

                        result += (
                            f"   Date: "
                            f"{email['date']}\n"
                        )

                    result += "\n"

                return {
                    "success": True,
                    "result": result,
                }

            except Exception as exc:

                return {
                    "success": False,
                    "error": (
                        "Could not load unread Gmail "
                        "emails: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }

        # ========================================================
        # UNKNOWN
        # ========================================================

        return {
            "success": False,
            "error": (
                f"Unknown Gmail operation: "
                f"{operation}"
            ),
        }