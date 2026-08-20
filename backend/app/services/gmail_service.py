from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# ============================================================
# GMAIL SCOPES
# ============================================================

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
]


# ============================================================
# GMAIL SERVICE
# ============================================================

class GmailService:
    """
    Handles Gmail authentication and Gmail API operations.

    Supported operations:

    - profile
    - unread
    - stats
    - message
    """

    def __init__(self):
        self.creds = None

        # ------------------------------------------------------
        # Keep paths relative to project/backend directory
        # ------------------------------------------------------

        self.base_dir = Path(__file__).resolve().parents[2]

        self.token_path = (
            self.base_dir / "token.json"
        )

        self.credentials_path = (
            self.base_dir / "credentials.json"
        )

    # ========================================================
    # AUTHENTICATION
    # ========================================================

    def authenticate(self):
        """
        Authenticate with Google.

        Handles:
        - existing valid token
        - expired token refresh
        - revoked/invalid refresh token
        - fresh OAuth login
        """

        # ------------------------------------------------------
        # Load existing token
        # ------------------------------------------------------

        if self.token_path.exists():

            try:

                self.creds = (
                    Credentials.from_authorized_user_file(
                        self.token_path,
                        SCOPES,
                    )
                )

            except Exception as exc:

                print(
                    "Could not load Gmail token:",
                    type(exc).__name__,
                    str(exc),
                )

                self.creds = None

        # ------------------------------------------------------
        # Valid credentials
        # ------------------------------------------------------

        if self.creds and self.creds.valid:

            return self.creds

        # ------------------------------------------------------
        # Refresh expired credentials
        # ------------------------------------------------------

        if (
            self.creds
            and self.creds.expired
            and self.creds.refresh_token
        ):

            try:

                print(
                    "Refreshing Gmail OAuth token..."
                )

                self.creds.refresh(
                    Request()
                )

                self.token_path.write_text(
                    self.creds.to_json(),
                    encoding="utf-8",
                )

                print(
                    "Gmail OAuth token refreshed."
                )

                return self.creds

            except Exception as exc:

                # ------------------------------------------------
                # IMPORTANT:
                #
                # If Google returns:
                #
                # invalid_grant:
                # Token has been expired or revoked
                #
                # delete the old token and authenticate again.
                # ------------------------------------------------

                print(
                    "Gmail token refresh failed:",
                    type(exc).__name__,
                    str(exc),
                )

                self.creds = None

                if self.token_path.exists():

                    try:
                        self.token_path.unlink()

                    except Exception as delete_exc:

                        print(
                            "Could not delete invalid "
                            "Gmail token:",
                            type(delete_exc).__name__,
                            str(delete_exc),
                        )

        # ------------------------------------------------------
        # Fresh OAuth authentication
        # ------------------------------------------------------

        if not self.credentials_path.exists():

            raise FileNotFoundError(
                "credentials.json was not found. "
                f"Expected at: {self.credentials_path}"
            )

        print(
            "Starting Gmail OAuth authentication..."
        )

        flow = (
            InstalledAppFlow.from_client_secrets_file(
                self.credentials_path,
                SCOPES,
            )
        )

        self.creds = (
            flow.run_local_server(
                port=0
            )
        )

        self.token_path.write_text(
            self.creds.to_json(),
            encoding="utf-8",
        )

        print(
            "Gmail authentication successful."
        )

        return self.creds

    # ========================================================
    # GMAIL API SERVICE
    # ========================================================

    def _service(self):

        creds = self.authenticate()

        return build(
            "gmail",
            "v1",
            credentials=creds,
        )

    # ========================================================
    # PROFILE / ACCOUNT STATISTICS
    # ========================================================

    def get_profile(self) -> dict:
        """
        Return Gmail account statistics.

        Gmail profile API provides:

        - emailAddress
        - messagesTotal
        - threadsTotal

        Note:
        Gmail API's messagesTotal is the total number of
        messages currently in the mailbox, while threadsTotal
        is the total number of threads.
        """

        service = self._service()

        profile = (
            service.users()
            .getProfile(
                userId="me",
            )
            .execute()
        )

        return {
            "emailAddress": profile.get(
                "emailAddress",
                "",
            ),
            "messagesTotal": int(
                profile.get(
                    "messagesTotal",
                    0,
                )
            ),
            "threadsTotal": int(
                profile.get(
                    "threadsTotal",
                    0,
                )
            ),
        }

    # ========================================================
    # UNREAD MESSAGE COUNT
    # ========================================================

    def get_unread_count(self) -> int:
        """
        Return the TOTAL number of unread Gmail messages.

        IMPORTANT:
        Do not use maxResults=10 here.

        The previous implementation returned only the first
        10 unread messages, which made the UI look like there
        were only 10 unread emails.
        """

        service = self._service()

        total_unread = 0

        page_token = None

        while True:

            response = (
                service.users()
                .messages()
                .list(
                    userId="me",
                    q="is:unread",
                    maxResults=500,
                    pageToken=page_token,
                )
                .execute()
            )

            messages = response.get(
                "messages",
                [],
            )

            total_unread += len(messages)

            page_token = response.get(
                "nextPageToken"
            )

            if not page_token:
                break

        return total_unread

    # ========================================================
    # READ MESSAGE COUNT
    # ========================================================

    def get_read_count(self) -> int:
        """
        Return the total number of read messages.

        Formula:

            read = total messages - unread messages
        """

        profile = self.get_profile()

        total_messages = int(
            profile.get(
                "messagesTotal",
                0,
            )
        )

        unread = self.get_unread_count()

        read = (
            total_messages
            - unread
        )

        # Safety against unexpected Gmail API data.
        if read < 0:
            read = 0

        return read

    # ========================================================
    # COMPLETE MAILBOX STATS
    # ========================================================

    def get_email_stats(self) -> dict:
        """
        Return total, unread and read email/message counts.
        """

        profile = self.get_profile()

        total = int(
            profile.get(
                "messagesTotal",
                0,
            )
        )

        unread = self.get_unread_count()

        read = total - unread

        if read < 0:
            read = 0

        return {
            "email": profile.get(
                "emailAddress",
                "",
            ),
            "total": total,
            "unread": unread,
            "read": read,
            "threads": int(
                profile.get(
                    "threadsTotal",
                    0,
                )
            ),
        }

    # ========================================================
    # UNREAD MESSAGE IDS
    # ========================================================

    def get_unread_messages(
        self,
        max_results: int = 10,
    ) -> list:

        service = self._service()

        results = (
            service.users()
            .messages()
            .list(
                userId="me",
                q="is:unread",
                maxResults=max_results,
            )
            .execute()
        )

        return results.get(
            "messages",
            [],
        )

    # ========================================================
    # ALL UNREAD MESSAGE IDS
    # ========================================================

    def get_all_unread_messages(self) -> list:
        """
        Return ALL unread message IDs.

        Unlike get_unread_messages(), this method does not
        stop at 10 messages.
        """

        service = self._service()

        messages = []

        page_token = None

        while True:

            response = (
                service.users()
                .messages()
                .list(
                    userId="me",
                    q="is:unread",
                    maxResults=500,
                    pageToken=page_token,
                )
                .execute()
            )

            messages.extend(
                response.get(
                    "messages",
                    [],
                )
            )

            page_token = response.get(
                "nextPageToken"
            )

            if not page_token:
                break

        return messages

    # ========================================================
    # GET SINGLE MESSAGE
    # ========================================================

    def get_message(
        self,
        message_id: str,
    ) -> dict:

        service = self._service()

        message = (
            service.users()
            .messages()
            .get(
                userId="me",
                id=message_id,
                format="metadata",
                metadataHeaders=[
                    "From",
                    "Subject",
                    "Date",
                ],
            )
            .execute()
        )

        payload = message.get(
            "payload",
            {},
        )

        headers = payload.get(
            "headers",
            [],
        )

        data = {
            "id": message_id,
            "from": "",
            "subject": "",
            "date": "",
            "snippet": message.get(
                "snippet",
                "",
            ),
        }

        for header in headers:

            name = header.get(
                "name",
                "",
            )

            value = header.get(
                "value",
                "",
            )

            if name.lower() == "from":

                data["from"] = value

            elif name.lower() == "subject":

                data["subject"] = value

            elif name.lower() == "date":

                data["date"] = value

        return data

    # ========================================================
    # UNREAD EMAIL DETAILS
    # ========================================================

    def get_unread_email_details(
        self,
        max_results: int = 10,
    ) -> list:
        """
        Return unread emails.

        max_results is intentionally preserved for compatibility.

        If max_results is None, all unread emails are returned.
        """

        if max_results is None:

            unread = (
                self.get_all_unread_messages()
            )

        else:

            unread = (
                self.get_unread_messages(
                    max_results
                )
            )

        emails = []

        for message in unread:

            message_id = message.get(
                "id"
            )

            if not message_id:
                continue

            try:

                emails.append(
                    self.get_message(
                        message_id
                    )
                )

            except Exception as exc:

                print(
                    "Could not read Gmail message:",
                    message_id,
                    type(exc).__name__,
                    str(exc),
                )

        return emails


# ============================================================
# GLOBAL SERVICE
# ============================================================

gmail_service = GmailService()