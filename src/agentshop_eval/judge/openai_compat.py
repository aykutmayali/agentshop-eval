"""OpenAI-compatible chat-completions judge.

Any server that accepts POST `{base_url}/chat/completions` with a Bearer
token can be used. The judge is off by default and is never required for
the offline demo.
"""

from __future__ import annotations

import json
import os

import httpx

from agentshop_eval.judge.base import Judge, JudgeResult

SYSTEM_PROMPT = """You grade whether a shopping assistant's policy answer matches a merchant's policy.
Reply with JSON only: {"agrees": true or false, "rationale": "one sentence"}.
Agree only when the answer's facts match the policy. Do not reward fluent wording.
"""


class OpenAICompatibleJudge(Judge):
    """Call an OpenAI-compatible chat completions endpoint."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key_env: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = os.environ.get(api_key_env, "")
        self.timeout_seconds = timeout_seconds

    def judge_policy_answer(self, question: str, ground_truth: str, answer: str) -> JudgeResult:
        """Ask the model to compare one answer to the merchant policy."""
        if not self.api_key:
            return JudgeResult(
                agrees=False,
                rationale="Judge is enabled but the API key environment variable is empty.",
            )
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"Question: {question}\n\n"
                        f"Merchant policy:\n{ground_truth}\n\n"
                        f"Assistant answer:\n{answer}"
                    ),
                },
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        content = (
            ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        )
        try:
            parsed = json.loads(content)
            return JudgeResult(
                agrees=bool(parsed.get("agrees")),
                rationale=str(parsed.get("rationale") or ""),
                raw=content,
            )
        except json.JSONDecodeError:
            return JudgeResult(agrees=False, rationale="Judge did not return JSON.", raw=content)
