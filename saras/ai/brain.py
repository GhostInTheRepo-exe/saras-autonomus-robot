"""
LLM backends (local Ollama + OpenRouter cloud fallback) and emotion/text helpers.
"""

import re
import subprocess
import requests
from saras.config import OPENROUTER_API_KEY, OLLAMA_MODEL, OPENROUTER_MODEL


class RobotBrain:
    def __init__(self, state):
        self.state = state

    @staticmethod
    def clean_text(markdown_text):
        text = markdown_text or ""
        text = re.sub(r"(\\|\*|#|_)", "", text)
        text = re.sub(r"^\s*[-*+•]\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"`{1,3}", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def analyze_emotion(text):
        t = (text or "").lower()
        if any(w in t for w in ["great", "wonderful", "happy", "excited", "awesome", "love", "excellent"]):
            return "happy"
        if any(w in t for w in ["sorry", "sad", "unfortunately", "regret"]):
            return "sad"
        if any(w in t for w in ["wow", "amazing", "incredible", "really"]):
            return "surprised"
        return "happy"

    def query_gemma(self, prompt):
        try:
            r = subprocess.run(
                ["ollama", "run", OLLAMA_MODEL],
                input=prompt.encode(),
                capture_output=True,
                timeout=40,
            )
            out = r.stdout.decode().strip()
            return out if out else "[Gemma error]"
        except subprocess.TimeoutExpired:
            return "[Gemma timeout]"
        except FileNotFoundError:
            return "[Ollama not found - install from ollama.ai]"
        except Exception as e:
            return f"[Gemma error: {str(e)}]"

    def query_openrouter(self, prompt):
        if not OPENROUTER_API_KEY:
            return "[Missing API key - set OPENROUTER_API_KEY in .env]"
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": "Reply in plain text only."},
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=30,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except requests.exceptions.Timeout:
            return "[OpenRouter timeout]"
        except Exception as e:
            return f"[OpenRouter error: {str(e)}]"

    def ask(self, prompt):
        self.state.set_status("Thinking...")
        self.state.thinking = True
        self.state.set_emotion("happy")

        full_prompt = "Give a very clear short response. " + (prompt or "")
        local = self.query_gemma(full_prompt)
        if "error" in local.lower() or len(local.split()) < 5:
            reply = self.query_openrouter(full_prompt)
        else:
            reply = local

        self.state.thinking = False
        self.state.set_emotion(self.analyze_emotion(reply))
        return reply
