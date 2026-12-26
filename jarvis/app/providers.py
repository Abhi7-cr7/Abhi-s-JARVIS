"""Calls to Groq (speech-to-text, chat) and Fish Audio (voice)."""

import json
from collections.abc import AsyncIterator

import httpx

from . import config

GROQ = "https://api.groq.com/openai/v1"
FISH_TTS = "https://api.fish.audio/v1/tts"
TIMEOUT = httpx.Timeout(60.0, connect=10.0)


class ProviderError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.message = message
        self.status = status


def explain(service: str, status: int) -> ProviderError:
    """Turn a provider status code into a message a person can act on."""
    if status in (401, 403):
        return ProviderError(f"{service} rejected the API key. Run setup_keys.py again.", 401)
    if status == 402:
        return ProviderError(f"{service} says the account is out of credit.", 402)
    if status == 429:
        return ProviderError(f"{service} rate limit reached. Wait a moment and try again.", 429)
    if status in (400, 404, 422):
        return ProviderError(
            f"{service} refused the request ({status}). Check the model names and voice ID in .env."
        )
    return ProviderError(f"{service} had a problem ({status}). Try again shortly.")


def _groq_headers() -> dict:
    return {"Authorization": f"Bearer {config.get('GROQ_API_KEY')}"}


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT)


async def transcribe(audio: bytes, content_type: str) -> str:
    ext = "mp4" if "mp4" in content_type else "ogg" if "ogg" in content_type else "webm"
    try:
        async with client() as http:
            r = await http.post(
                f"{GROQ}/audio/transcriptions",
                headers=_groq_headers(),
                files={"file": (f"speech.{ext}", audio, content_type)},
                data={"model": config.get("GROQ_STT_MODEL", "whisper-large-v3-turbo")},
            )
    except httpx.HTTPError:
        raise ProviderError("Cannot reach Groq. Check your internet connection.")
    if r.status_code != 200:
        raise explain("Groq", r.status_code)
    return r.json().get("text", "").strip()


async def chat_stream(messages: list[dict]) -> AsyncIterator[str]:
    model = config.get("GROQ_CHAT_MODEL", "openai/gpt-oss-120b")
    body = {"model": model, "messages": messages, "stream": True, "max_completion_tokens": 1024}
    if "gpt-oss" in model:  # keep replies quick and hide the model's reasoning
        body |= {"reasoning_effort": "low", "include_reasoning": False}
    try:
        async with client() as http:
            async with http.stream(
                "POST", f"{GROQ}/chat/completions", headers=_groq_headers(), json=body
            ) as r:
                if r.status_code != 200:
                    raise explain("Groq", r.status_code)
                async for line in r.aiter_lines():
                    if not line.startswith("data: ") or line == "data: [DONE]":
                        continue
                    chunk = json.loads(line[6:])
                    if "error" in chunk:
                        raise ProviderError("Groq stopped the reply with an error.")
                    for choice in chunk.get("choices", []):
                        text = choice.get("delta", {}).get("content")
                        if text:
                            yield text
    except httpx.HTTPError:
        raise ProviderError("Cannot reach Groq. Check your internet connection.")


async def speak(text: str) -> bytes:
    try:
        async with client() as http:
            r = await http.post(
                FISH_TTS,
                headers={
                    "Authorization": f"Bearer {config.get('FISH_API_KEY')}",
                    "model": config.get("FISH_TTS_MODEL", "s2.1-pro-free"),
                },
                json={
                    "text": text,
                    "reference_id": config.get("FISH_VOICE_ID"),
                    "format": "mp3",
                    "latency": "balanced",
                },
            )
    except httpx.HTTPError:
        raise ProviderError("Cannot reach Fish Audio. Check your internet connection.")
    if r.status_code != 200:
        raise explain("Fish Audio", r.status_code)
    return r.content
