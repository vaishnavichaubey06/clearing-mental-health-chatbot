"""Provider-independent LLM access.

The rest of the app only knows about `LLMClient.reply(messages)`. This file holds the one
implementation we use today: any OpenAI-compatible /chat/completions endpoint (such as the
local FreeLLMAPI router). To switch providers later, add another class with the same
`reply` method and change `get_llm_client`.

Rules kept here on purpose:
- No canned or keyword replies. If the model cannot answer, we raise a clear error.
- Errors shown to users never contain the API key, the provider's raw response, or the
  user's message text.
- Logs contain only the error type and HTTP status, never message content.
"""

import logging
from typing import Protocol

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

MAX_REPLY_CHARS = 8000  # hard safety cap on what we store and return


class LLMError(Exception):
    """Base class. `status_code` and `public_message` are safe to show to the client."""

    status_code = 502
    public_message = "The AI service returned an error. Please try again."


class LLMNotConfigured(LLMError):
    status_code = 503
    public_message = "The AI service is not configured on the server."


class LLMAuthFailed(LLMError):
    status_code = 503
    public_message = "The server's AI credentials were rejected."


class LLMUnavailable(LLMError):
    status_code = 503
    public_message = "The AI service is not reachable right now. Please try again shortly."


class LLMTimeout(LLMError):
    status_code = 504
    public_message = "The AI service took too long to respond. Please try again."


class LLMQuotaExceeded(LLMError):
    status_code = 503
    public_message = "The AI service has reached its usage limit for now. Please try again later."


class LLMModelUnavailable(LLMError):
    status_code = 503
    public_message = "The configured AI model is unavailable."


class LLMBadResponse(LLMError):
    status_code = 502
    public_message = "The AI service returned an unusable reply. Please try again."


class LLMClient(Protocol):
    def reply(self, messages: list[dict]) -> str: ...


class OpenAICompatibleClient:
    name = "openai-compatible"

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float,
        max_tokens: int,
        transport: httpx.BaseTransport | None = None,  # tests inject a fake transport
    ):
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._transport = transport

    def reply(self, messages: list[dict]) -> str:
        if not self._api_key or not self._model:
            raise LLMNotConfigured()

        try:
            with httpx.Client(
                timeout=httpx.Timeout(self._timeout, connect=5.0),
                transport=self._transport,
            ) as client:
                response = client.post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model,
                        "messages": messages,
                        "max_tokens": self._max_tokens,
                    },
                )
        except httpx.TimeoutException:
            logger.warning("LLM request timed out")
            raise LLMTimeout()
        except httpx.HTTPError as exc:
            logger.warning("LLM request failed: %s", type(exc).__name__)
            raise LLMUnavailable()

        status = response.status_code
        if status != 200:
            logger.warning("LLM provider returned HTTP %s", status)
            if status in (401, 403):
                raise LLMAuthFailed()
            if status == 404:
                raise LLMModelUnavailable()
            if status == 429:
                raise LLMQuotaExceeded()
            if status >= 500:
                raise LLMUnavailable()
            raise LLMBadResponse()

        return self._parse(response)

    @staticmethod
    def _parse(response: httpx.Response) -> str:
        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            logger.warning("LLM response had an unexpected shape")
            raise LLMBadResponse()

        if isinstance(content, list):  # some servers return a list of text parts
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            logger.warning("LLM returned an empty reply")
            raise LLMBadResponse()
        return content.strip()[:MAX_REPLY_CHARS]


def get_llm_client() -> LLMClient:
    s = get_settings()
    return OpenAICompatibleClient(
        base_url=s.llm_base_url,
        api_key=s.llm_api_key,
        model=s.llm_model,
        timeout=s.llm_timeout_seconds,
        max_tokens=s.llm_max_tokens,
    )
