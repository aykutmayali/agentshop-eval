"""Provider interface for an optional LLM judge.

The rest of the tool must keep working when no judge is configured. A new
provider only needs to implement `judge_policy_answer`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class JudgeResult:
    """A judge verdict for one free-text answer."""

    agrees: bool
    rationale: str
    raw: str = ""


class Judge(ABC):
    """Grade a free-text answer against merchant ground truth."""

    @abstractmethod
    def judge_policy_answer(self, question: str, ground_truth: str, answer: str) -> JudgeResult:
        """Return whether the answer matches the policy text, with a short reason."""
