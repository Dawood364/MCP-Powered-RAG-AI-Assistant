import httpx


class LLM:
    """
    Handles communication with the local Ollama server.
    """

    def __init__(
        self,
        model: str = "qwen2.5:7b",
        base_url: str = "http://localhost:11434",
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
    ) -> str:
        """
        Send a prompt to Ollama and return the generated response.
        """

        # ----------------------------------------
        # Build prompt
        # ----------------------------------------

        final_prompt = prompt

        if system_prompt:
            final_prompt = (
                f"{system_prompt}\n\n"
                f"User:\n{prompt}\n\n"
                f"Assistant:"
            )

        # ----------------------------------------
        # HTTP timeout configuration
        # ----------------------------------------
        #
        # Local LLMs can take a while to generate,
        # especially with a 7B model.
        #
        # Read timeout is the important one here.
        #

        timeout = httpx.Timeout(
            connect=10.0,
            read=300.0,
            write=30.0,
            pool=30.0,
        )

        # ----------------------------------------
        # Send request to Ollama
        # ----------------------------------------

        try:

            async with httpx.AsyncClient(
                timeout=timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": final_prompt,
                        "stream": False,
                    },
                )

                response.raise_for_status()

        # ----------------------------------------
        # Timeout
        # ----------------------------------------

        except httpx.ReadTimeout:

            return (
                "The local AI model took too long to respond. "
                "Please try the question again."
            )

        except httpx.ConnectTimeout:

            return (
                "Could not connect to the Ollama server. "
                "Please make sure Ollama is running."
            )

        except httpx.ConnectError:

            return (
                "Could not connect to Ollama at "
                f"{self.base_url}. "
                "Please make sure Ollama is running."
            )

        except httpx.HTTPStatusError as exc:

            return (
                "Ollama returned an HTTP error: "
                f"{exc.response.status_code}"
            )

        except httpx.RequestError as exc:

            return (
                "There was a problem communicating "
                f"with Ollama: {exc}"
            )

        # ----------------------------------------
        # Parse response
        # ----------------------------------------

        try:

            data = response.json()

        except ValueError:

            return (
                "Ollama returned an invalid response."
            )

        # ----------------------------------------
        # Extract generated text
        # ----------------------------------------

        generated_response = data.get(
            "response"
        )

        if not generated_response:

            return (
                "Ollama did not return a response."
            )

        return generated_response.strip()


llm = LLM()