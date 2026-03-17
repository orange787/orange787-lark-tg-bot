"""Claude (Anthropic) LLM implementation."""

from __future__ import annotations

import json
import logging
from typing import Any

import anthropic

from src.services.llm.base import BaseLLM

logger = logging.getLogger(__name__)


class ClaudeLLM(BaseLLM):
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514", base_url: str = "") -> None:
        kwargs: dict = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = anthropic.AsyncAnthropic(**kwargs)
        self.model = model

    async def complete(
        self,
        prompt: str,
        system: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
        response_format: str | None = None,
        images: list[str] | None = None,
    ) -> str:
        if images:
            content: list[dict] = []
            for data_url in images:
                if data_url.startswith("data:"):
                    header, b64data = data_url.split(",", 1)
                    media_type = header.split(":")[1].split(";")[0]
                    content.append({
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": b64data},
                    })
            content.append({"type": "text", "text": prompt})
            messages = [{"role": "user", "content": content}]
        else:
            messages = [{"role": "user", "content": prompt}]

        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        response = await self.client.messages.create(**kwargs)
        return response.content[0].text

    async def complete_json(
        self,
        prompt: str,
        system: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
        images: list[str] | None = None,
    ) -> dict[str, Any]:
        if system:
            system += "\n\nIMPORTANT: Return ONLY valid JSON, no markdown fences."
        else:
            system = "Return ONLY valid JSON, no markdown fences."

        text = await self.complete(prompt, system, temperature, max_tokens, images=images)

        # Strip markdown fences if present
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        return json.loads(text)
