"""Local web server for JARVIS."""

import json
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import config, personality, providers

MAX_AUDIO = 10 * 1024 * 1024

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Only answer to this computer's own names.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


def guard(x_jarvis: str = Header(default="")):
    """A custom header stops other websites from spending your API credit."""
    if x_jarvis != "1":
        raise HTTPException(403, "Forbidden")
    if config.missing():
        raise HTTPException(503, "API keys are not set yet. Run setup_keys.py, then restart.")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=40)


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@app.exception_handler(providers.ProviderError)
async def provider_error(_: Request, exc: providers.ProviderError):
    return JSONResponse({"detail": exc.message}, status_code=exc.status)


@app.get("/api/status")
def status():
    return {"missing": config.missing(), "title": config.get("USER_TITLE", "sir")}


@app.post("/api/stt", dependencies=[Depends(guard)])
async def stt(request: Request):
    audio = bytearray()
    async for chunk in request.stream():
        audio.extend(chunk)
        if len(audio) > MAX_AUDIO:
            raise HTTPException(413, "That recording is too long.")
    if not audio:
        raise HTTPException(400, "The recording was empty.")
    content_type = request.headers.get("content-type", "audio/webm")
    return {"text": await providers.transcribe(bytes(audio), content_type)}


@app.post("/api/chat", dependencies=[Depends(guard)])
async def chat(body: ChatRequest):
    system = personality.system_prompt(config.get("USER_TITLE", "sir"))
    messages = [{"role": "system", "content": system}]
    messages += [m.model_dump() for m in body.messages]

    async def lines():
        try:
            async for text in providers.chat_stream(messages):
                yield json.dumps({"delta": text}) + "\n"
            yield json.dumps({"done": True}) + "\n"
        except providers.ProviderError as exc:
            yield json.dumps({"error": exc.message}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@app.post("/api/tts", dependencies=[Depends(guard)])
async def tts(body: SpeakRequest):
    return Response(await providers.speak(body.text), media_type="audio/mpeg")


app.mount("/", StaticFiles(directory=config.ROOT / "static", html=True), name="static")
