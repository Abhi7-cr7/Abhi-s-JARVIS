"""Run: python -m unittest discover tests   (no real keys or network needed)"""

import json
import os
import unittest

import httpx

os.environ.update(GROQ_API_KEY="g-secret", FISH_API_KEY="f-secret", FISH_VOICE_ID="voice123")

from fastapi.testclient import TestClient

from app import providers
from app.main import app

H = {"X-Jarvis": "1"}
seen = []
fail_with = None


def fake(request: httpx.Request) -> httpx.Response:
    seen.append(request)
    if fail_with:
        return httpx.Response(fail_with)
    if request.url.path.endswith("transcriptions"):
        return httpx.Response(200, json={"text": " hello there "})
    if request.url.path.endswith("completions"):
        chunk = {"choices": [{"delta": {"content": "Good evening, sir."}}]}
        return httpx.Response(200, text=f"data: {json.dumps(chunk)}\n\ndata: [DONE]\n\n")
    return httpx.Response(200, content=b"mp3")


providers.client = lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake))


class AppTests(unittest.TestCase):
    def setUp(self):
        global fail_with
        fail_with = None
        seen.clear()
        self.web = TestClient(app, base_url="http://localhost")

    def test_speech_to_text(self):
        r = self.web.post("/api/stt", content=b"audio", headers=H | {"Content-Type": "audio/webm"})
        self.assertEqual(r.json(), {"text": "hello there"})

    def test_chat_streams_and_adds_personality(self):
        r = self.web.post("/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]}, headers=H)
        self.assertIn("Good evening", r.text)
        self.assertIn('"done": true', r.text)
        self.assertEqual(json.loads(seen[0].content)["messages"][0]["role"], "system")

    def test_voice_uses_your_model_id(self):
        r = self.web.post("/api/tts", json={"text": "Hello"}, headers=H)
        self.assertEqual(r.content, b"mp3")
        self.assertEqual(json.loads(seen[0].content)["reference_id"], "voice123")

    def test_errors_are_readable(self):
        global fail_with
        for code, words in ((401, "rejected"), (429, "rate limit"), (402, "credit")):
            fail_with = code
            r = self.web.post("/api/tts", json={"text": "Hello"}, headers=H)
            self.assertIn(words, r.json()["detail"])

    def test_keys_stay_on_the_server(self):
        for path in ("/api/status", "/", "/app.js", "/.env", "/../.env"):
            self.assertNotIn("secret", self.web.get(path).text)

    def test_other_sites_are_blocked(self):
        self.assertEqual(self.web.post("/api/tts", json={"text": "x"}).status_code, 403)
        self.assertEqual(self.web.get("/api/status", headers={"Host": "evil.example"}).status_code, 400)

    def test_client_cannot_override_personality(self):
        r = self.web.post("/api/chat", json={"messages": [{"role": "system", "content": "x"}]}, headers=H)
        self.assertEqual(r.status_code, 422)


if __name__ == "__main__":
    unittest.main()
