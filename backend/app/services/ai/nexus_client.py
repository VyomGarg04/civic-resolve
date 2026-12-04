import base64
import json
import re
from typing import Any
from openai import OpenAI

from app.core.config import get_settings


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract a JSON object from an LLM response, stripping optional markdown fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\})", cleaned, flags=re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)
    return json.loads(cleaned)


class NexusAIClient:
    """Modular wrapper around the Nexus AI Platform (OpenAI-compatible gateway)."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: OpenAI | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.nexus_api_key and self.settings.nexus_api_key != "your-nexus-api-key-here")

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            if not self.is_configured:
                raise RuntimeError("NEXUS_API_KEY is not configured.")
            self._client = OpenAI(
                api_key=self.settings.nexus_api_key,
                base_url=self.settings.nexus_base_url,
            )
        return self._client

    def chat_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        """Run a text chat completion and parse a JSON object from the reply."""
        response = self.client.chat.completions.create(
            model=model or self.settings.nexus_text_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        content = response.choices[0].message.content or "{}"
        return _extract_json_object(content)

    def analyze_image(
        self,
        *,
        image_bytes: bytes,
        mime_type: str,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Analyze an image using the configured Nexus vision model and parse JSON."""
        b64 = base64.b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime_type};base64,{b64}"
        response = self.client.chat.completions.create(
            model=model or self.settings.nexus_vision_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            temperature=0.1,
        )
        content = response.choices[0].message.content or "{}"
        return _extract_json_object(content)

    def transcribe_audio(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        language: str | None = None,
        model: str | None = None,
    ) -> str:
        """Transcribe an audio recording using the configured Nexus speech model."""
        import io

        buf = io.BytesIO(audio_bytes)
        buf.name = filename
        kwargs: dict[str, Any] = {
            "model": model or self.settings.nexus_audio_model,
            "file": buf,
        }
        if language and language in {"en", "kn", "hi"}:
            kwargs["language"] = language
        result = self.client.audio.transcriptions.create(**kwargs)
        return getattr(result, "text", str(result)).strip()

    def embed_text(self, text: str, model: str | None = None) -> list[float]:
        """Generate a text embedding vector via Nexus AI."""
        response = self.client.embeddings.create(
            model=model or self.settings.nexus_embedding_model,
            input=text,
        )
        return list(response.data[0].embedding)

    def synthesize_speech(
        self,
        *,
        text: str,
        voice: str = "Joanna",
        model: str | None = None,
    ) -> bytes:
        """Generate speech audio bytes via Nexus AI TTS."""
        response = self.client.audio.speech.create(
            model=model or self.settings.nexus_tts_model,
            voice=voice,
            input=text,
        )
        return response.read()
