from dataclasses import dataclass
from enum import Enum
import re


class ActionType(str, Enum):
    CHAT = "chat"
    TOOL = "tool"
    RAG = "rag"


@dataclass
class Plan:
    action: ActionType
    tool: str | None = None


class Planner:
    """
    Decides how a user request should be handled.

    Important:
    Document-aware routing is also handled in AIAgent.chat()
    when an active document is supplied.
    """

    async def plan(self, message: str) -> Plan:

        text = message.lower().strip()

        if not text:
            return Plan(action=ActionType.CHAT)

        # ========================================
        # CALCULATOR
        # ========================================

        if re.search(
            r"\d+\s*[\+\-\*/]\s*\d+",
            text,
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="calculator",
            )

        # ========================================
        # EXPLICIT RAG QUESTIONS
        # ========================================

        if self._is_rag_question(text):
            return Plan(
                action=ActionType.RAG
            )

        # ========================================
        # SPOTIFY
        # ========================================

        if (
            re.match(r"^play\s*$", text)
            or re.match(r"^play\s+.+", text)
            or text in {
                "pause",
                "pause spotify",
                "pause music",
                "resume",
                "resume spotify",
                "resume music",
                "next",
                "next song",
                "next track",
                "next spotify song",
                "skip",
                "skip song",
                "skip track",
                "previous",
                "previous song",
                "previous track",
                "previous spotify song",
            }
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="spotify",
            )

        if any(
            keyword in text
            for keyword in [
                "spotify",
                "liked songs",
                "saved songs",
                "liked music",
                "playlist",
                "playlists",
            ]
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="spotify",
            )

        # ========================================
        # WEATHER
        # ========================================

        if any(
            keyword in text
            for keyword in [
                "weather",
                "temperature",
                "forecast",
                "rain",
                "humidity",
                "wind",
            ]
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="weather",
            )

        # ========================================
        # GITHUB
        # ========================================

        if any(
            keyword in text
            for keyword in [
                "github",
                "repository",
                "repositories",
                "repo",
                "repos",
                "commit",
                "commits",
                "branch",
                "branches",
                "issue",
                "issues",
                "pull request",
            ]
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="github",
            )

        # ========================================
        # GMAIL
        # ========================================

        if any(
            keyword in text
            for keyword in [
                "gmail",
                "email",
                "emails",
                "mail",
                "inbox",
                "unread",
            ]
        ):
            return Plan(
                action=ActionType.TOOL,
                tool="gmail",
            )

        # ========================================
        # NORMAL CHAT
        # ========================================

        return Plan(
            action=ActionType.CHAT
        )

    # ========================================
    # RAG DETECTION
    # ========================================

    @staticmethod
    def _is_rag_question(text: str) -> bool:

        text = text.lower().strip()

        # ========================================
        # DOCUMENT / PDF
        # ========================================

        document_patterns = [
            r"\baccording\s+to\b",
            r"\bfrom\s+(?:the|my|this)\s+(?:document|pdf|file)\b",
            r"\bin\s+(?:the|my|this)\s+(?:document|pdf|file)\b",
            r"\baccording\s+to\s+.*\bpdf\b",
            r"\baccording\s+to\s+.*\bdocument\b",
            r"\baccording\s+to\s+.*\boffer\s+letter\b",

            r"\bdocument\s+(?:says|mentions|contains|states|shows)\b",
            r"\bpdf\s+(?:says|mentions|contains|states|shows)\b",

            r"\buploaded\s+(?:document|documents|file|files|pdf|pdfs)\b",

            r"\boffer\s+letter\b",

            r"\bdawood\s+tahir\s+offer\s+letter\b",
            r"\bdawood\s+tahir\s+offer\s+letter\.pdf\b",
        ]

        if any(
            re.search(pattern, text)
            for pattern in document_patterns
        ):
            return True

        # ========================================
        # CV / RESUME
        # ========================================

        cv_patterns = [
            r"\bmy\s+cv\b",
            r"\bmy\s+resume\b",
            r"\bmy\s+résumé\b",
            r"\bthe\s+cv\b",
            r"\bthe\s+resume\b",
            r"\bdawood'?s?\s+cv\b",
            r"\bdawood'?s?\s+resume\b",

            r"\baccording\s+to\s+.*\bcv\b",
            r"\baccording\s+to\s+.*\bresume\b",

            r"\bfrom\s+.*\bcv\b",
            r"\bfrom\s+.*\bresume\b",

            r"\bin\s+.*\bcv\b",
            r"\bin\s+.*\bresume\b",
        ]

        if any(
            re.search(pattern, text)
            for pattern in cv_patterns
        ):
            return True

        # ========================================
        # PERSONAL DOCUMENT QUESTIONS
        # ========================================

        personal_patterns = [
            r"\bwhat\s+(?:is|are)\s+my\s+skills?\b",
            r"\bwhat\s+(?:is|are)\s+my\s+education\b",
            r"\bwhat\s+(?:is|are)\s+my\s+qualifications?\b",
            r"\bwhat\s+(?:is|are)\s+my\s+degree\b",
            r"\bwhat\s+(?:is|are)\s+my\s+experience\b",
            r"\bwhat\s+(?:is|are)\s+my\s+projects?\b",
            r"\bwhat\s+(?:is|are)\s+my\s+certifications?\b",
            r"\bwhat\s+(?:is|are)\s+my\s+achievements?\b",
            r"\bwhere\s+did\s+i\s+study\b",
            r"\bwhere\s+did\s+i\s+graduate\b",
            r"\bwhat\s+university\s+do\s+i\s+attend\b",
            r"\bwhat\s+university\s+did\s+i\s+attend\b",
        ]

        if any(
            re.search(pattern, text)
            for pattern in personal_patterns
        ):
            return True

        # ========================================
        # GENERAL FILE REFERENCES
        # ========================================

        keywords = [
            "my documents",
            "my document",
            "my files",
            "my file",
            "uploaded document",
            "uploaded documents",
            "uploaded file",
            "uploaded files",
            "uploaded pdf",
            "uploaded pdfs",
            "knowledge base",
        ]

        return any(
            keyword in text
            for keyword in keywords
        )


planner = Planner()