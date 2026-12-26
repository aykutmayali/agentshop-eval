"""Optional LLM-as-judge for free-text answers. Disabled unless the config turns it on."""

from agentshop_eval.judge.base import Judge, JudgeResult
from agentshop_eval.judge.openai_compat import OpenAICompatibleJudge

__all__ = ["Judge", "JudgeResult", "OpenAICompatibleJudge"]
