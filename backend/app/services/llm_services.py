import re
import time
import random
import asyncio
from openai import AsyncOpenAI, APITimeoutError, APIConnectionError
from typing import Callable, Awaitable
from app.core.config import settings
from app.core.constants import LLM_PROVIDERS, RETRYABLE_STATUS_CODES


class TranslationError(RuntimeError):
    pass


ProgressCallback = Callable[[dict], Awaitable[None]]

# Longest we will ever sleep because a provider asked us to.
_MAX_SERVER_WAIT = 65.0


class RateGate:
    """
    Shared by every concurrent request of one translation job.

    * Spaces requests so we never exceed `requests_per_minute`.
    * When any request is told "slow down" (HTTP 429), *all* workers pause until
      the cool-down ends instead of each one burning a retry attempt.
    """

    def __init__(self, requests_per_minute: int):
        self._interval = 60.0 / requests_per_minute if requests_per_minute > 0 else 0.0
        self._next_slot = 0.0
        self._cooldown_until = 0.0
        self._lock = asyncio.Lock()

    async def wait_turn(self) -> None:
        async with self._lock:
            now = time.monotonic()
            start = max(now, self._next_slot, self._cooldown_until)
            self._next_slot = start + self._interval
        delay = start - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)

    def cool_down(self, seconds: float) -> None:
        self._cooldown_until = max(
            self._cooldown_until, time.monotonic() + seconds)


def _server_wait_seconds(error: Exception) -> float | None:
    """Reads Retry-After / X-RateLimit-Reset from an HTTP error, if present."""
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None

    retry_after = headers.get("retry-after")
    if retry_after:
        try:
            return min(float(retry_after), _MAX_SERVER_WAIT)
        except ValueError:
            pass

    reset = headers.get("x-ratelimit-reset")  # OpenRouter: epoch milliseconds
    if reset:
        try:
            seconds = float(reset) / 1000.0 - time.time()
            if 0 < seconds < 3600:
                return min(seconds, _MAX_SERVER_WAIT)
        except ValueError:
            pass

    return None


def _is_daily_quota_error(error: Exception) -> bool:
    """A 429 that says the *daily* free quota is used up. Retrying is pointless."""
    text = str(error).lower()
    return "per-day" in text or "per day" in text or ("daily" in text and "limit" in text)


class LLM():
    def __init__(self, system_prompt: str = None, gate: RateGate | None = None):
        self.system_prompt = system_prompt
        self.provider = (settings.llm_provider or "").strip()
        self.model_name = (settings.llm_model_name or "").strip()
        self.api_key = (settings.llm_api_key or "").strip()
        self.fallback_model_name = (
            settings.llm_fallback_model_name or "").strip()
        self.gate = gate or RateGate(settings.llm_requests_per_minute)
        self.json_mode = settings.llm_json_mode

        self._check_requirements()
        self.base_url = self._get_base_url()

        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=settings.llm_request_timeout,
            max_retries=0,
            default_headers={
                "X-Title": settings.app_name
            }
        )

    def _check_requirements(self) -> None:
        if not self.provider:
            raise TranslationError(
                "LLM_PROVIDER is not configured. Add your LLM provider's name to environment variables."
            )

        _valid_providers = [*LLM_PROVIDERS, 'custom']
        if self.provider.lower() not in _valid_providers:
            raise ValueError(
                f"LLM_PROVIDER '{self.provider}' is not supported. Supported providers are: {', '.join(_valid_providers)}."
            )

        if (self.provider.lower() not in LLM_PROVIDERS) and (
                not (settings.llm_base_url or "").strip()):
            raise TranslationError(
                "LLM_BASE_URL is not configured. Add your LLM provider's base URL to environment variables."
            )

        if not self.model_name:
            raise TranslationError(
                "LLM_MODEL_NAME is not configured. Add your LLM name to environment variables."
            )

        if not self.api_key:
            raise TranslationError(
                "LLM_API_KEY is not configured. Add your LLM provider's key to environment variables."
            )

    def _get_base_url(self) -> str:
        config_base_url = (settings.llm_base_url or "").strip()

        if config_base_url:
            return config_base_url.rstrip("/")
        else:
            return LLM_PROVIDERS.get(self.provider.lower()).rstrip("/")

    async def close(self) -> None:
        await self.client.close()

    def _build_kwargs(self, model: str, prompt: str, system_prompt: str, max_tokens: int) -> dict:
        kwargs = dict(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=settings.llm_temperature,
            max_tokens=max_tokens,
        )
        if self.json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        # Thinking models can spend most of the time "reasoning" before answering.
        # OpenRouter lets us cap that with a unified `reasoning` field.
        effort = (settings.llm_reasoning_effort or "").strip().lower()
        if effort and self.provider.lower() == "openrouter":
            kwargs["extra_body"] = {"reasoning": {"enabled": False}} if effort == "none" \
                else {"reasoning": {"effort": effort}}
        return kwargs

    async def request_model(self, model: str, prompt: str, system_prompt: str | None = None,
                            max_tokens: int | None = None) -> str:
        await self.gate.wait_turn()
        system_prompt = system_prompt or self.system_prompt
        max_tokens = max_tokens or settings.llm_max_output_tokens

        try:
            response = await self.client.chat.completions.create(
                **self._build_kwargs(model, prompt, system_prompt, max_tokens))
        except Exception as e:
            status = getattr(e, "status_code", None)
            # Some models reject response_format. Turn JSON mode off once and retry.
            if status == 400 and self.json_mode and "response_format" in str(e).lower():
                self.json_mode = False
                response = await self.client.chat.completions.create(
                    **self._build_kwargs(model, prompt, system_prompt, max_tokens))
            else:
                raise

        choices = response.choices
        if not choices:
            raise RuntimeError(
                "LLM API returned no choices. Please check your request and try again.")

        content = choices[0].message.content
        if isinstance(content, list):
            # Some OpenAI-compatible APIs return content blocks.
            content = "".join(
                str(part.get("text", "")) for part in content if isinstance(part, dict)
            )

        if not isinstance(content, str) or not content.strip():
            raise RuntimeError(
                "LLM API returned an empty response. Please check your request and try again.")

        # Some "thinking" models inline their reasoning in the answer.
        content = re.sub(r"<think>.*?</think>", "", content,
                         flags=re.DOTALL | re.IGNORECASE)

        return content.strip()

    async def generate_with_retry(self, model: str, prompt: str, attempts: int,
                                  progress: ProgressCallback | None = None,
                                  batch_number: int = 0, total_batches: int = 0,
                                  system_prompt: str | None = None,
                                  max_tokens: int | None = None) -> str:
        last_error: Exception | None = None
        for attempt in range(attempts):
            server_wait: float | None = None
            try:
                return await self.request_model(model, prompt, system_prompt, max_tokens)
            except (APITimeoutError, APIConnectionError) as e:
                last_error = e
            except Exception as e:
                last_error = e
                status = getattr(e, "status_code", None)
                if status not in RETRYABLE_STATUS_CODES:
                    raise

                if status == 429:
                    if _is_daily_quota_error(e):
                        raise TranslationError(
                            "The provider's DAILY request quota for this model is used up "
                            "(OpenRouter free models: ~50 requests/day, ~1000 after a $10 top-up). "
                            "Retrying will not help: wait for the reset, add credit, "
                            "or switch to another model/provider. " + str(e)
                        ) from e
                    server_wait = _server_wait_seconds(e)

            if attempt < attempts - 1:
                delay = min(
                    settings.llm_retry_initial_delay * (2 ** attempt),
                    settings.llm_retry_max_delay
                )
                delay *= random.uniform(0.8, 1.2)
                if server_wait is not None:
                    delay = max(delay, server_wait)

                # Make every other worker wait too, so they don't all hammer the API.
                self.gate.cool_down(delay)

                if progress:
                    await progress({"stage": "retrying", "status": f"Temporary LLM API issue. Retrying batch {batch_number}/{total_batches} in {delay:.1f}s...", "batch": batch_number, "total_batches": total_batches, "retry_attempt": attempt + 1})

                await asyncio.sleep(delay)

        raise last_error or RuntimeError(
            "LLM API request failed without an error detail.")
