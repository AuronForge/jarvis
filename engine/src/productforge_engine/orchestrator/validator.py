"""Structured JSON extraction, Pydantic validation, and auto-repair retry loop."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from ..providers.base import LLMProvider, LLMRequest, LLMResponse, ProviderError

T = TypeVar("T", bound=BaseModel)

_FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_object(raw_text: str) -> dict:
    """Extract the first valid JSON object from raw model/CLI stdout."""
    text = raw_text.strip()
    if not text:
        raise ValueError("Resposta vazia do provedor.")

    # 1. Direct parse
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # 2. Markdown code fence ```json ... ```
    for match in _FENCED_JSON_RE.finditer(text):
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue

    # 3. Balanced outer brace scan (handles leading/trailing CLI banners)
    start_idx = text.find("{")
    if start_idx != -1:
        depth = 0
        in_string = False
        escape = False
        for idx in range(start_idx, len(text)):
            ch = text[idx]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
            else:
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = text[start_idx : idx + 1]
                        parsed = json.loads(candidate)
                        if isinstance(parsed, dict):
                            return parsed
                        break

    raise ValueError(f"Não foi possível extrair um objeto JSON válido da resposta: {text[:300]}")


async def generate_structured(
    provider: LLMProvider,
    request: LLMRequest,
    schema_model: type[T],
    fallback_provider: LLMProvider | None = None,
    max_repairs: int = 2,
) -> tuple[T, LLMResponse]:
    """Call an LLM provider and validate the result against a Pydantic schema.

    If parsing or Pydantic validation fails (common with noisy CLI outputs),
    automatically runs up to `max_repairs` self-repair retries.
    """
    json_schema = schema_model.model_json_schema()
    enriched_request = request.model_copy(
        update={"json_schema": json_schema, "schema_name": schema_model.__name__}
    )

    last_error: Exception | None = None
    last_response: LLMResponse | None = None
    current_provider = provider
    current_request = enriched_request

    for attempt in range(max_repairs + 1):
        try:
            response = await current_provider.generate(current_request)
            last_response = response
            parsed_dict = extract_json_object(response.content)
            validated = schema_model.model_validate(parsed_dict)
            return validated, response
        except (ValueError, json.JSONDecodeError, ValidationError, ProviderError) as exc:
            last_error = exc
            if attempt >= max_repairs:
                break

            # On the last repair attempt, switch to fallback provider if available
            if attempt == max_repairs - 1 and fallback_provider and fallback_provider.status().available:
                current_provider = fallback_provider

            previous_text = (last_response.content[:3500] if last_response else "<sem resposta>")
            repair_prompt = (
                "Your previous output failed JSON schema validation.\n\n"
                f"Validation error:\n{exc}\n\n"
                f"Previous output:\n{previous_text}\n\n"
                "Fix the JSON so it strictly matches the required JSON Schema. "
                "Return ONLY the repaired JSON object with no extra text."
            )
            current_request = enriched_request.model_copy(
                update={
                    "user_prompt": repair_prompt,
                    "temperature": 0.0,
                }
            )

    raise ProviderError(
        f"Falha ao obter saída estruturada ({schema_model.__name__}) após {max_repairs + 1} tentativas: {last_error}"
    )
