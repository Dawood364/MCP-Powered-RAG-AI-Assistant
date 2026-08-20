import ast
import operator
import re
from typing import Any

from app.agent.llm import llm
from app.agent.planner import (
    planner,
    ActionType,
    Plan,
)
from app.agent.prompt import SYSTEM_PROMPT
from app.mcp.manager import mcp_manager
from app.rag.retriever import retriever


class AIAgent:
    """
    Main AI Agent.

    Supports:

    - Normal AI chat
    - Persistent RAG
    - Multiple uploaded documents
    - Document-specific questions
    - Calculator
    - Weather
    - GitHub
    - Gmail
    - Spotify

    AUTO routing priority:

        1. Explicit GitHub request
        2. Explicit Gmail request
        3. Explicit Spotify request
        4. Calculator
        5. Weather
        6. Explicit document
        7. RAG document question
        8. Normal AI / planner

    Important:
    - Calculator is handled locally and safely.
    - Service requests do not unnecessarily go through RAG.
    - Existing MCP interfaces are preserved.
    """

    # ============================================================
    # RAG CONFIGURATION
    # ============================================================

    MAX_RAG_CONTEXT_CHARS = 12000

    # ============================================================
    # DOCUMENT KEYWORDS
    # ============================================================

    DOCUMENT_KEYWORDS = {
        "cv",
        "resume",
        "curriculum",
        "document",
        "documents",
        "pdf",
        "uploaded",
        "upload",
        "file",
        "files",

        "skills",
        "skill",
        "experience",
        "experiences",
        "education",
        "project",
        "projects",
        "designation",
        "internship",
        "intern",
        "salary",
        "stipend",
        "qualification",
        "degree",
        "university",
        "coursework",
        "technologies",
        "technology",
        "programming",
        "framework",
        "frameworks",
        "database",
        "databases",

        "phone",
        "contact",
        "address",
        "about",

        "company",
        "job",
        "employment",
        "position",
        "department",
        "joining",
        "timings",
        "timing",
        "duration",
        "allowance",
    }

    # ============================================================
    # STRONG DOCUMENT PHRASES
    # ============================================================

    DOCUMENT_PHRASES = (
        "according to",
        "according to my cv",
        "according to the cv",
        "according to dawood cv",
        "according to my resume",
        "according to the resume",

        "in my cv",
        "in the cv",
        "in dawood cv",

        "in my resume",
        "in the resume",

        "from my cv",
        "from the cv",
        "from dawood cv",

        "from my resume",
        "from the resume",

        "in my document",
        "in the document",
        "from my document",
        "from the document",

        "uploaded document",
        "uploaded file",
        "uploaded pdf",
    )

    # ============================================================
    # DOCUMENT TYPE TERMS
    # ============================================================

    CV_TERMS = (
        "cv",
        "resume",
        "curriculum",
    )

    OFFER_TERMS = (
        "offer letter",
        "offer",
    )

    # ============================================================
    # GET ACTIVE DOCUMENT
    # ============================================================

    def get_active_document(
        self,
        document_source: str | None = None,
        message: str | None = None,
    ) -> str | None:

        if document_source:

            document_source = document_source.strip()

            if document_source:

                print(
                    "Explicit RAG document:",
                    document_source,
                )

                return document_source

        if message:

            selected = self.find_document_from_query(
                message
            )

            if selected:

                print(
                    "Document matched from query:",
                    selected,
                )

                return selected

        try:

            latest = retriever.get_latest_source()

        except Exception as exc:

            print(
                "Latest document error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        if latest:

            latest = latest.strip()

            if latest:

                print(
                    "Using latest indexed document:",
                    latest,
                )

                return latest

        return None

    # ============================================================
    # FIND DOCUMENT FROM QUERY
    # ============================================================

    def find_document_from_query(
        self,
        message: str,
    ) -> str | None:

        if not message or not message.strip():
            return None

        text = message.lower().strip()

        try:

            documents = retriever.list_documents()

        except Exception as exc:

            print(
                "Could not list documents:",
                type(exc).__name__,
                str(exc),
            )

            return None

        if not documents:
            return None

        candidates: list[tuple[int, str]] = []

        for document in documents:

            if not isinstance(document, dict):
                continue

            source = document.get("source")

            if not source:
                continue

            source = str(source).strip()

            if not source:
                continue

            source_lower = source.lower()

            score = 0

            # ----------------------------------------------------
            # Normalize filename
            # ----------------------------------------------------

            filename = re.sub(
                r"\.(pdf|doc|docx|txt|md)$",
                "",
                source_lower,
            )

            # ----------------------------------------------------
            # Exact filename
            # ----------------------------------------------------

            if filename and filename in text:
                score += 200

            # ----------------------------------------------------
            # Filename words
            # ----------------------------------------------------

            filename_words = re.findall(
                r"[a-z0-9]+",
                filename,
            )

            for word in filename_words:

                if len(word) < 3:
                    continue

                if word in text:
                    score += 10

            # ----------------------------------------------------
            # CV
            # ----------------------------------------------------

            mentions_cv = any(
                term in text
                for term in self.CV_TERMS
            )

            if mentions_cv:

                if (
                    "cv" in source_lower
                    or "resume" in source_lower
                    or "curriculum" in source_lower
                ):
                    score += 100

            # ----------------------------------------------------
            # Offer letter
            # ----------------------------------------------------

            mentions_offer = any(
                term in text
                for term in self.OFFER_TERMS
            )

            if mentions_offer:

                if (
                    "offer" in source_lower
                    or "letter" in source_lower
                ):
                    score += 100

            # ----------------------------------------------------
            # CV questions
            # ----------------------------------------------------

            cv_question_terms = (
                "skills",
                "skill",
                "projects",
                "project",
                "experience",
                "education",
                "degree",
                "university",
                "coursework",
                "programming",
                "framework",
                "frameworks",
                "technology",
                "technologies",
                "database",
                "databases",
            )

            if any(
                term in text
                for term in cv_question_terms
            ):

                if (
                    "cv" in source_lower
                    or "resume" in source_lower
                ):
                    score += 60

            # ----------------------------------------------------
            # Offer-letter questions
            # ----------------------------------------------------

            offer_question_terms = (
                "stipend",
                "salary",
                "designation",
                "joining",
                "duty",
                "timings",
                "timing",
                "allowance",
                "department",
                "position",
                "duration",
            )

            if any(
                term in text
                for term in offer_question_terms
            ):

                if (
                    "offer" in source_lower
                    or "letter" in source_lower
                ):
                    score += 60

            if score > 0:

                candidates.append(
                    (
                        score,
                        source,
                    )
                )

        if not candidates:
            return None

        candidates.sort(
            key=lambda item: (
                item[0],
                item[1].lower(),
            ),
            reverse=True,
        )

        return candidates[0][1]

    # ============================================================
    # DOCUMENT QUESTION DETECTION
    # ============================================================

    @classmethod
    def looks_like_document_question(
        cls,
        message: str,
    ) -> bool:

        if not message or not message.strip():
            return False

        text = message.lower().strip()

        for phrase in cls.DOCUMENT_PHRASES:

            if phrase in text:
                return True

        words = set(
            re.findall(
                r"\b[a-zA-Z]+\b",
                text,
            )
        )

        if words.intersection(
            cls.DOCUMENT_KEYWORDS
        ):
            return True

        return False

    # ============================================================
    # GITHUB REQUEST DETECTION
    # ============================================================

    @staticmethod
    def looks_like_github_request(
        message: str,
    ) -> bool:

        if not message:
            return False

        text = message.lower().strip()

        github_terms = (
            "github",
            "repo",
            "repos",
            "repository",
            "repositories",
            "commit",
            "commits",
            "branch",
            "branches",
            "issue",
            "issues",
            "pull request",
            "pull requests",
            "github profile",
            "github account",
        )

        return any(
            term in text
            for term in github_terms
        )

    # ============================================================
    # GMAIL REQUEST DETECTION
    # ============================================================

    @staticmethod
    def looks_like_gmail_request(
        message: str,
    ) -> bool:

        if not message or not message.strip():
            return False

        text = message.lower().strip()

        document_phrases = (
            "according to my cv",
            "according to the cv",
            "according to dawood cv",
            "according to my resume",
            "according to the resume",
            "in my cv",
            "in the cv",
            "in dawood cv",
            "in my resume",
            "in the resume",
            "from my cv",
            "from the cv",
            "from dawood cv",
            "from my resume",
            "from the resume",
            "in my document",
            "from my document",
            "uploaded document",
            "uploaded file",
            "uploaded pdf",
        )

        if any(
            phrase in text
            for phrase in document_phrases
        ):
            return False

        gmail_terms = (
            "gmail",
            "email",
            "emails",
            "e-mail",
            "e-mails",
            "mail",
            "mails",
            "inbox",
            "unread",
            "read email",
            "read emails",
        )

        return any(
            term in text
            for term in gmail_terms
        )

    # ============================================================
    # GMAIL OPERATION DETECTION
    # ============================================================

    @staticmethod
    def detect_gmail_operation(
        message: str,
    ) -> str:

        text = (
            message or ""
        ).lower().strip()

        show_unread_phrases = (
            "show unread",
            "show my unread",
            "show unread emails",
            "show my unread emails",
            "list unread",
            "list my unread",
            "list unread emails",
            "list my unread emails",
            "display unread",
            "display my unread",
            "which emails are unread",
            "which email is unread",
            "what emails are unread",
            "what email is unread",
            "check unread emails",
            "check my unread emails",
        )

        if any(
            phrase in text
            for phrase in show_unread_phrases
        ):
            return "unread"

        count_phrases = (
            "how many email",
            "how many emails",
            "how many mail",
            "how many mails",
            "number of email",
            "number of emails",
            "number of mail",
            "number of mails",
            "total email",
            "total emails",
            "total mail",
            "total mails",
            "email count",
            "emails count",
            "mail count",
            "how many unread",
            "how many unread email",
            "how many unread emails",
            "number of unread",
            "number of unread email",
            "number of unread emails",
            "unread count",
            "how many read",
            "how many read email",
            "how many read emails",
            "number of read",
            "number of read email",
            "number of read emails",
            "read count",
        )

        if any(
            phrase in text
            for phrase in count_phrases
        ):
            return "stats"

        if (
            "unread emails" in text
            or "unread email" in text
            or "unread mail" in text
        ):
            return "unread"

        profile_phrases = (
            "gmail profile",
            "gmail account",
            "my gmail account",
            "my gmail profile",
            "gmail address",
            "gmail information",
        )

        if any(
            phrase in text
            for phrase in profile_phrases
        ):
            return "profile"

        if (
            "email" in text
            or "emails" in text
            or "mail" in text
            or "mails" in text
        ):
            return "stats"

        return "profile"

    # ============================================================
    # SPOTIFY REQUEST DETECTION
    # ============================================================

    @staticmethod
    def looks_like_spotify_request(
        message: str,
    ) -> bool:

        if not message:
            return False

        text = message.lower().strip()

        spotify_terms = (
            "spotify",
            "play song",
            "play music",
            "pause music",
            "pause spotify",
            "resume music",
            "resume spotify",
            "next song",
            "next track",
            "previous song",
            "previous track",
            "liked songs",
            "saved songs",
            "spotify playlist",
            "spotify playlists",
        )

        if any(
            term in text
            for term in spotify_terms
        ):
            return True

        if re.match(
            r"^\s*play\s+.+",
            text,
        ):
            return True

        return False

    # ============================================================
    # CALCULATOR REQUEST DETECTION
    # ============================================================

    @staticmethod
    def looks_like_calculator_request(
        message: str,
    ) -> bool:

        if not message or not message.strip():
            return False

        text = message.lower().strip()

        cleaned = re.sub(
            r"^\s*"
            r"(what\s+is|calculate|calculator|how\s+much\s+is)"
            r"\s+",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()

        expression_pattern = (
            r"^[0-9+\-*/%().\s]+$"
        )

        if re.fullmatch(
            expression_pattern,
            cleaned,
        ):

            if re.search(
                r"[+\-*/%]",
                cleaned,
            ):
                return True

        return bool(
            re.search(
                r"\d+(?:\.\d+)?\s*"
                r"(?:\+|-|\*{1,2}|/|//|%)\s*"
                r"\d+(?:\.\d+)?",
                text,
            )
        )

    # ============================================================
    # SAFE CALCULATOR
    # ============================================================

    @staticmethod
    def calculate_expression(
        message: str,
    ) -> str:

        if not message or not message.strip():
            return (
                "Please provide a mathematical expression."
            )

        text = message.strip()

        text = re.sub(
            r"^\s*"
            r"(what\s+is|calculate|calculator|how\s+much\s+is)"
            r"\s+",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()

        expression_match = re.search(
            r"[0-9][0-9+\-*/%().\s]*",
            text,
        )

        if expression_match:
            expression = (
                expression_match.group(0).strip()
            )
        else:
            expression = text

        if not expression:
            return (
                "Please provide a mathematical expression."
            )

        if len(expression) > 200:
            return (
                "The mathematical expression is too long."
            )

        allowed_nodes = (
            ast.Expression,
            ast.BinOp,
            ast.UnaryOp,
            ast.Constant,
            ast.Add,
            ast.Sub,
            ast.Mult,
            ast.Div,
            ast.FloorDiv,
            ast.Mod,
            ast.Pow,
            ast.UAdd,
            ast.USub,
        )

        operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.FloorDiv: operator.floordiv,
            ast.Mod: operator.mod,
            ast.Pow: operator.pow,
        }

        def evaluate(node):

            if not isinstance(
                node,
                allowed_nodes,
            ):
                raise ValueError(
                    "Unsupported mathematical operation."
                )

            if isinstance(
                node,
                ast.Expression,
            ):
                return evaluate(node.body)

            if isinstance(
                node,
                ast.Constant,
            ):

                if isinstance(
                    node.value,
                    bool,
                ):
                    raise ValueError(
                        "Boolean values are not allowed."
                    )

                if not isinstance(
                    node.value,
                    (int, float),
                ):
                    raise ValueError(
                        "Only numbers are allowed."
                    )

                return node.value

            if isinstance(
                node,
                ast.UnaryOp,
            ):

                value = evaluate(
                    node.operand
                )

                if isinstance(
                    node.op,
                    ast.UAdd,
                ):
                    return +value

                if isinstance(
                    node.op,
                    ast.USub,
                ):
                    return -value

                raise ValueError(
                    "Unsupported unary operation."
                )

            if isinstance(
                node,
                ast.BinOp,
            ):

                left = evaluate(
                    node.left
                )

                right = evaluate(
                    node.right
                )

                operation = operators.get(
                    type(node.op)
                )

                if operation is None:
                    raise ValueError(
                        "Unsupported mathematical operation."
                    )

                if isinstance(
                    node.op,
                    ast.Pow,
                ):

                    if abs(right) > 100:
                        raise ValueError(
                            "Exponent is too large."
                        )

                if isinstance(
                    node.op,
                    (
                        ast.Div,
                        ast.FloorDiv,
                        ast.Mod,
                    ),
                ):

                    if right == 0:
                        raise ZeroDivisionError(
                            "Division by zero."
                        )

                return operation(
                    left,
                    right,
                )

            raise ValueError(
                "Unsupported mathematical expression."
            )

        try:

            tree = ast.parse(
                expression,
                mode="eval",
            )

            result = evaluate(tree)

        except ZeroDivisionError:

            return "Cannot divide by zero."

        except (
            SyntaxError,
            ValueError,
            TypeError,
        ):

            return (
                "Invalid mathematical expression. "
                "Example: 25 * 4"
            )

        except Exception as exc:

            print(
                "Calculator error:",
                type(exc).__name__,
                str(exc),
            )

            return (
                "Unable to calculate that expression."
            )

        if isinstance(
            result,
            float,
        ):

            if result.is_integer():
                return str(
                    int(result)
                )

            return f"{result:.15g}"

        return str(result)

    # ============================================================
    # WEATHER REQUEST DETECTION
    # ============================================================

    @staticmethod
    def looks_like_weather_request(
        message: str,
    ) -> bool:

        if not message:
            return False

        text = message.lower().strip()

        weather_terms = (
            "weather",
            "temperature",
            "forecast",
            "rain",
            "humidity",
            "wind",
        )

        return any(
            term in text
            for term in weather_terms
        )

    # ============================================================
    # RAG RESPONSE
    # ============================================================

    async def generate_rag_response(
        self,
        message: str,
        document_source: str | None = None,
    ) -> str | None:

        if not document_source:
            return None

        document_source = (
            document_source.strip()
        )

        if not document_source:
            return None

        try:

            if not retriever.document_exists(
                document_source
            ):

                print(
                    "RAG document does not exist:",
                    document_source,
                )

                return None

        except Exception as exc:

            print(
                "Document verification error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        try:

            context = await retriever.get_context(
                query=message,
                source=document_source,
            )

        except Exception as exc:

            print(
                "RAG retrieval error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        if not context or not context.strip():

            print(
                "RAG returned no context."
            )

            return None

        context = self.limit_rag_context(
            context
        )

        rag_prompt = f"""
You are a highly accurate document question-answering
assistant.

The DOCUMENT CONTEXT below is the ONLY source of truth.

Do NOT use:
- general knowledge
- internet knowledge
- previous conversations
- assumptions
- guesses
- invented information

DOCUMENT:
{document_source}

USER QUESTION:
{message}

DOCUMENT CONTEXT:
{context}

============================================================
RULES
============================================================

1. Answer ONLY from the document context.

2. Carefully inspect all supplied chunks.

3. Combine information from multiple chunks when needed.

4. If the user asks for a list, include all supported items.

5. Do not invent missing information.

6. Preserve exact names, dates, numbers, salaries,
   stipends, timings and titles.

7. If the user asks for skills, include the technical skills
   explicitly supported by the document.

8. If the requested information is NOT contained in the
   document context, answer exactly:

I couldn't find that information in your uploaded document.

9. Do not answer from memory.

10. Keep the response concise but complete.

============================================================
FORMAT
============================================================

Answer:
<direct answer>

Sources:
{document_source}
"""

        try:

            response = await llm.generate(
                prompt=rag_prompt,
                system_prompt=None,
            )

        except Exception as exc:

            print(
                "RAG generation error:",
                type(exc).__name__,
                str(exc),
            )

            return None

        if not response:
            return None

        response = str(
            response
        ).strip()

        if not response:
            return None

        return response

    # ============================================================
    # LIMIT RAG CONTEXT
    # ============================================================

    @classmethod
    def limit_rag_context(
        cls,
        context: str,
    ) -> str:

        if not context:
            return ""

        if len(context) <= cls.MAX_RAG_CONTEXT_CHARS:
            return context

        return (
            context[:cls.MAX_RAG_CONTEXT_CHARS]
            + "\n\n"
            "[Additional retrieved context was omitted "
            "because of the context-size limit.]"
        )

    # ============================================================
    # MAIN CHAT
    # ============================================================

    async def chat(
        self,
        message: str,
        selected_tool: str = "auto",
        document_source: str | None = None,
    ) -> str:

        message = (
            message or ""
        ).strip()

        if document_source:
            document_source = (
                document_source.strip()
            )

        if not message:
            return "Please enter a message."

        # ========================================================
        # MANUAL TOOL
        # ========================================================

        if selected_tool != "auto":

            valid_tools = {
                "calculator",
                "weather",
                "github",
                "gmail",
                "spotify",
            }

            if selected_tool not in valid_tools:

                return (
                    f"Unknown tool: {selected_tool}"
                )

            plan = Plan(
                action=ActionType.TOOL,
                tool=selected_tool,
            )

        # ========================================================
        # AUTO MODE
        # ========================================================

        else:

            # ====================================================
            # 1. GITHUB
            # ====================================================

            if self.looks_like_github_request(
                message
            ):

                plan = Plan(
                    action=ActionType.TOOL,
                    tool="github",
                )

                print(
                    "Automatic GitHub tool selected."
                )

            # ====================================================
            # 2. GMAIL
            # ====================================================

            elif self.looks_like_gmail_request(
                message
            ):

                plan = Plan(
                    action=ActionType.TOOL,
                    tool="gmail",
                )

                print(
                    "Automatic Gmail tool selected."
                )

                print(
                    "Gmail operation:",
                    self.detect_gmail_operation(
                        message
                    ),
                )

            # ====================================================
            # 3. SPOTIFY
            # ====================================================

            elif self.looks_like_spotify_request(
                message
            ):

                plan = Plan(
                    action=ActionType.TOOL,
                    tool="spotify",
                )

                print(
                    "Automatic Spotify tool selected."
                )

            # ====================================================
            # 4. CALCULATOR
            # ====================================================

            elif self.looks_like_calculator_request(
                message
            ):

                plan = Plan(
                    action=ActionType.TOOL,
                    tool="calculator",
                )

                print(
                    "Automatic Calculator tool selected."
                )

            # ====================================================
            # 5. WEATHER
            # ====================================================

            elif self.looks_like_weather_request(
                message
            ):

                plan = Plan(
                    action=ActionType.TOOL,
                    tool="weather",
                )

                print(
                    "Automatic Weather tool selected."
                )

            # ====================================================
            # 6. EXPLICIT DOCUMENT
            # ====================================================

            elif document_source:

                plan = Plan(
                    action=ActionType.RAG
                )

                print(
                    "RAG forced by selected document:",
                    document_source,
                )

            # ====================================================
            # 7. DOCUMENT QUESTION
            # ====================================================

            elif self.looks_like_document_question(
                message
            ):

                active_document = (
                    self.get_active_document(
                        document_source=None,
                        message=message,
                    )
                )

                if active_document:

                    document_source = (
                        active_document
                    )

                    plan = Plan(
                        action=ActionType.RAG
                    )

                    print(
                        "Automatic RAG selected."
                    )

                    print(
                        "RAG document:",
                        document_source,
                    )

                else:

                    plan = await planner.plan(
                        message
                    )

            # ====================================================
            # 8. NORMAL AI
            # ====================================================

            else:

                plan = await planner.plan(
                    message
                )

        # ========================================================
        # NORMAL CHAT
        # ========================================================

        if plan.action == ActionType.CHAT:

            try:

                return await llm.generate(
                    prompt=message,
                    system_prompt=SYSTEM_PROMPT,
                )

            except Exception as exc:

                print(
                    "LLM error:",
                    type(exc).__name__,
                    str(exc),
                )

                return (
                    "The AI service is currently "
                    "unavailable. "
                    f"Error: {type(exc).__name__}"
                )

        # ========================================================
        # RAG
        # ========================================================

        if plan.action == ActionType.RAG:

            if not document_source:

                document_source = (
                    self.get_active_document(
                        message=message
                    )
                )

            if not document_source:

                return (
                    "No indexed document is available. "
                    "Please upload a document first."
                )

            rag_response = (
                await self.generate_rag_response(
                    message=message,
                    document_source=document_source,
                )
            )

            if rag_response is not None:
                return rag_response

            return (
                "I couldn't find that information "
                "in your uploaded document.\n\n"
                f"Sources:\n{document_source}"
            )

        # ========================================================
        # MCP TOOL
        # ========================================================

        if plan.action == ActionType.TOOL:

            try:

                return await self.execute_tool(
                    plan=plan,
                    message=message,
                )

            except Exception as exc:

                print(
                    "Tool execution error:",
                    type(exc).__name__,
                    str(exc),
                )

                if plan.tool == "gmail":

                    return (
                        "Gmail request failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                if plan.tool == "github":

                    return (
                        "GitHub request failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                if plan.tool == "spotify":

                    return (
                        "Spotify request failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                if plan.tool == "weather":

                    return (
                        "Weather request failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                if plan.tool == "calculator":

                    return (
                        "Calculator request failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                return (
                    "Tool request failed: "
                    f"{type(exc).__name__}"
                )

        return "Unknown action."

    # ============================================================
    # TOOL EXECUTION
    # ============================================================

    async def execute_tool(
        self,
        plan: Plan,
        message: str,
    ) -> str:

        result = None

        # ========================================================
        # CALCULATOR
        # ========================================================

        if plan.tool == "calculator":

            if not self.looks_like_calculator_request(
                message
            ):

                return (
                    "The Calculator tool only handles "
                    "calculation requests. "
                    "For example: 25 * 4"
                )

            # IMPORTANT:
            #
            # Calculator is intentionally handled locally.
            #
            # Do NOT send calculator requests to Gmail,
            # GitHub, Spotify, or another MCP service.
            #
            return self.calculate_expression(
                message
            )

        # ========================================================
        # WEATHER
        # ========================================================

        elif plan.tool == "weather":

            city = self.extract_weather_city(
                message
            )

            if not city:

                return (
                    "The Weather tool only handles "
                    "weather requests. "
                    "Please provide a city. "
                    "For example: Weather in Lahore"
                )

            result = await mcp_manager.execute(
                tool_name="weather",
                city=city,
            )

        # ========================================================
        # GITHUB
        # ========================================================

        elif plan.tool == "github":

            text = message.lower()

            github_keywords = (
                "github",
                "repo",
                "repos",
                "repository",
                "repositories",
                "commit",
                "commits",
                "branch",
                "branches",
                "issue",
                "issues",
                "pull request",
            )

            if not any(
                keyword in text
                for keyword in github_keywords
            ):

                return (
                    "The GitHub tool only handles "
                    "GitHub requests."
                )

            operation = "profile"

            if any(
                word in text
                for word in (
                    "repo",
                    "repos",
                    "repository",
                    "repositories",
                )
            ):

                operation = "repositories"

            elif any(
                word in text
                for word in (
                    "commit",
                    "commits",
                )
            ):

                operation = "commits"

            elif any(
                word in text
                for word in (
                    "branch",
                    "branches",
                )
            ):

                operation = "branches"

            elif any(
                word in text
                for word in (
                    "issue",
                    "issues",
                )
            ):

                operation = "issues"

            result = await mcp_manager.execute(
                tool_name="github",
                operation=operation,
            )

        # ========================================================
        # GMAIL
        # ========================================================

        elif plan.tool == "gmail":

            operation = (
                self.detect_gmail_operation(
                    message
                )
            )

            print(
                "Executing Gmail operation:",
                operation,
            )

            result = await mcp_manager.execute(
                tool_name="gmail",
                operation=operation,
            )

        # ========================================================
        # SPOTIFY
        # ========================================================

        elif plan.tool == "spotify":

            result = await self.execute_spotify(
                message
            )

        else:

            return "Unknown tool."

        # ========================================================
        # SPECIAL RESULT FORMATTING
        # ========================================================

        if plan.tool == "github":

            return self.format_github_result(
                result,
                message,
            )

        return self.format_tool_result(
            result
        )

    # ============================================================
    # GITHUB RESULT FORMAT
    # ============================================================

    @staticmethod
    def format_github_result(
        result: Any,
        message: str,
    ) -> str:

        if result is None:

            return (
                "GitHub did not return a result."
            )

        if not isinstance(
            result,
            dict,
        ):

            return str(result)

        if not result.get("success"):

            return str(
                result.get(
                    "error",
                    "The GitHub request failed.",
                )
            )

        data = result.get("result")

        if data is None:

            return (
                "GitHub returned no data."
            )

        text = (
            message or ""
        ).lower()

        wants_count = any(
            phrase in text
            for phrase in (
                "how many repo",
                "how many repos",
                "how many repositor",
                "number of repo",
                "number of repos",
                "number of repositories",
                "total repo",
                "total repos",
                "total repositories",
                "repo count",
                "repository count",
            )
        )

        if wants_count:

            if isinstance(
                data,
                list,
            ):

                return (
                    f"You have {len(data)} "
                    "repositories on GitHub."
                )

            if isinstance(
                data,
                dict,
            ):

                repositories = data.get(
                    "repositories"
                )

                if isinstance(
                    repositories,
                    list,
                ):

                    return (
                        f"You have "
                        f"{len(repositories)} "
                        "repositories on GitHub."
                    )

                count = data.get(
                    "count"
                )

                if isinstance(
                    count,
                    int,
                ):

                    return (
                        f"You have {count} "
                        "repositories on GitHub."
                    )

        return AIAgent.format_tool_result(
            result
        )

    # ============================================================
    # SPOTIFY
    # ============================================================

    async def execute_spotify(
        self,
        message: str,
    ):

        text = (
            message or ""
        ).lower().strip()

        # ========================================================
        # PLAY SONG
        # ========================================================

        if re.match(
            r"^play\s+.+",
            text,
        ):

            song_name = (
                self.extract_spotify_song_name(
                    message
                )
            )

            if not song_name:

                return {
                    "success": False,
                    "error": (
                        "Please provide a song name."
                    ),
                }

            print(
                "Spotify play request:",
                song_name,
            )

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="play_song",
                query=song_name,
            )

        # ========================================================
        # RESUME
        # ========================================================

        if text in {
            "play",
            "play spotify",
            "play music",
            "resume",
            "resume spotify",
            "resume music",
        }:

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="play",
            )

        # ========================================================
        # PAUSE
        # ========================================================

        if text in {
            "pause",
            "pause spotify",
            "pause music",
        }:

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="pause",
            )

        # ========================================================
        # NEXT
        # ========================================================

        if text in {
            "next",
            "next song",
            "next track",
            "next spotify song",
            "skip",
            "skip song",
            "skip track",
        }:

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="next",
            )

        # ========================================================
        # PREVIOUS
        # ========================================================

        if text in {
            "previous",
            "previous song",
            "previous track",
            "previous spotify song",
        }:

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="previous",
            )

        # ========================================================
        # PLAYLIST SONGS
        # ========================================================

        if any(
            phrase in text
            for phrase in (
                "songs in playlist",
                "playlist songs",
                "tracks in playlist",
            )
        ):

            return {
                "success": False,
                "error": (
                    "Playlist song lookup is ready, "
                    "but I need the playlist ID."
                ),
            }

        # ========================================================
        # PLAYLISTS
        # ========================================================

        if any(
            word in text
            for word in (
                "playlist",
                "playlists",
            )
        ):

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="playlists",
            )

        # ========================================================
        # LIKED
        # ========================================================

        if any(
            phrase in text
            for phrase in (
                "liked songs",
                "saved songs",
                "liked music",
            )
        ):

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="liked",
            )

        # ========================================================
        # SEARCH
        # ========================================================

        if "search" in text:

            query = (
                self.extract_spotify_search_query(
                    message
                )
            )

            if not query:

                return {
                    "success": False,
                    "error": (
                        "Please provide something "
                        "to search on Spotify."
                    ),
                }

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="search",
                query=query,
            )

        # ========================================================
        # PROFILE
        # ========================================================

        if text in {
            "spotify",
            "spotify profile",
            "spotify account",
            "my spotify",
            "my spotify profile",
        }:

            return await mcp_manager.execute(
                tool_name="spotify",
                operation="profile",
            )

        return {
            "success": False,
            "error": (
                "The Spotify tool only handles "
                "Spotify requests such as Play, Pause, "
                "Next, Previous, playlists, liked songs, "
                "search, or Spotify profile."
            ),
        }

    # ============================================================
    # FORMAT TOOL RESULT
    # ============================================================

    @staticmethod
    def format_tool_result(
        result: Any,
    ) -> str:

        if result is None:

            return (
                "The tool did not return a result."
            )

        if not isinstance(
            result,
            dict,
        ):

            return str(result)

        if result.get("success"):

            value = result.get(
                "result",
                "",
            )

            if value is None:
                return "The tool completed successfully."

            return str(value)

        return str(
            result.get(
                "error",
                "The tool request failed.",
            )
        )

    # ============================================================
    # WEATHER CITY
    # ============================================================

    @staticmethod
    def extract_weather_city(
        message: str,
    ) -> str:

        if not message:
            return ""

        text = message.strip()

        text = re.sub(
            r"[?!.,]+",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        ).strip()

        text = re.sub(
            r"^\s*"
            r"(what\s+is|what's|tell\s+me|show\s+me|give\s+me|check)"
            r"\s+",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\b(weather|temperature|forecast|rain|humidity|wind)\b",
            " ",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\b(today|tomorrow|now|currently|tonight|"
            r"this\s+morning|this\s+evening)\b",
            " ",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\b(in|for|at|of)\b",
            " ",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        ).strip()

        if not text:
            return ""

        if not re.fullmatch(
            r"[a-zA-Z][a-zA-Z\s\-']*",
            text,
        ):
            return ""

        return text.title()

    # ============================================================
    # SPOTIFY SONG NAME
    # ============================================================

    @staticmethod
    def extract_spotify_song_name(
        message: str,
    ) -> str:

        text = message.strip()

        text = re.sub(
            r"^[?!.,\s]+|[?!.,\s]+$",
            "",
            text,
        )

        text = re.sub(
            r"^\s*play\s+",
            "",
            text,
            count=1,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"^\s*spotify\s+",
            "",
            text,
            count=1,
            flags=re.IGNORECASE,
        )

        return text.strip()

    # ============================================================
    # SPOTIFY SEARCH QUERY
    # ============================================================

    @staticmethod
    def extract_spotify_search_query(
        message: str,
    ) -> str:

        text = message.strip()

        text = re.sub(
            r"[?!.,]+",
            "",
            text,
        )

        text = re.sub(
            r"\bspotify\b",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\bsearch\b",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"^\s*for\s+",
            "",
            text,
            flags=re.IGNORECASE,
        )

        return text.strip()


# ================================================================
# GLOBAL AGENT
# ================================================================

agent = AIAgent()