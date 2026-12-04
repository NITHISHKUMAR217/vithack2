import json
import logging
from typing import Any, Dict, Optional
import httpx

from backend.config import get_settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Configurable OpenAI-compatible async client with structured JSON output and safe fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_available(self) -> bool:
        return self.settings.llm_enabled

    async def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        image_base64: Optional[str] = None,
        temperature: float = 0.25,
    ) -> Optional[Dict[str, Any]]:
        if not self.is_available:
            return None

        url = f"{self.settings.openai_base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        if image_base64:
            clean_b64 = image_base64.split(",")[-1]
            user_content: Any = [
                {"type": "text", "text": user_prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{clean_b64}", "detail": "high"},
                },
            ]
            model = self.settings.vision_model
        else:
            user_content = user_prompt
            model = self.settings.openai_model

        payload = {
            "model": model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                raw_text = data["choices"][0]["message"]["content"]
                return json.loads(raw_text)
        except Exception as exc:
            logger.warning("LLM API unavailable or failed (%s); falling back to rule-based engine.", exc)
            return None


llm_client = LLMClient()
