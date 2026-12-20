import random
import asyncio
from openai import AsyncOpenAI, APITimeoutError, APIConnectionError
from typing import Callable, Awaitable
from app.core.config import settings
from app.core.constants import LLM_PROVIDERS, RETRYABLE_STATUS_CODES


class TranslationError(RuntimeError):
    pass


ProgressCallback = Callable[[dict], Awaitable[None]]


class LLM():
    def __init__(self, system_prompt: str = None):
        self.system_prompt = system_prompt
        self.provider = (settings.llm_provider or "").strip()
        self.model_name = (settings.llm_model_name or "").strip()
        self.api_key = (settings.llm_api_key or "").strip()
        self.fallback_model_name = (
            settings.llm_fallback_model_name or "").strip()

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

    async def request_model(self, model: str, prompt: str) -> str:
        response = await self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=settings.llm_max_output_tokens,
            response_format={"type": "json_object"}
        )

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

        return content.strip()

    async def generate_with_retry(self, model: str, prompt: str, attempts: int, progress: ProgressCallback | None = None, batch_number: int = 0, total_batches: int = 0) -> str:
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                return await self.request_model(model, prompt)
            except (APITimeoutError, APIConnectionError) as e:
                last_error = e
            except Exception as e:
                last_error = e
                status = getattr(e, "status_code", None)
                if status not in RETRYABLE_STATUS_CODES:
                    raise

            if attempt < attempts - 1:
                delay = min(
                    settings.llm_retry_initial_delay * (2 ** attempt),
                    settings.llm_retry_max_delay
                )
                delay *= random.uniform(0.8, 1.2)

                if progress:
                    await progress({"stage": "retrying", "status": f"Temporary LLM API issue. Retrying batch {batch_number}/{total_batches} in {delay:.1f}s...", "batch": batch_number, "total_batches": total_batches, "retry_attempt": attempt + 1})

                await asyncio.sleep(delay)

        raise last_error or RuntimeError(
            "LLM API request failed without an error detail.")
