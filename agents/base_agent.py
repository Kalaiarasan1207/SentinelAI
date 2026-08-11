"""
base_agent.py
-------------
Shared plumbing for every SentinelAI agent. Each agent is just a Claude
call with a specific role/system prompt and a JSON-shaped output contract.

If no ANTHROPIC_API_KEY is set in the environment, agents fall back to a
deterministic simulated response so the whole pipeline still runs end to
end for demo purposes (with an explicit "[SIMULATED]" flag so it's never
confused for real model output).
"""

import json
import os
import re

MODEL = "claude-sonnet-5"


def _get_client():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        from anthropic import Anthropic
        return Anthropic(api_key=api_key)
    except ImportError:
        return None


class BaseAgent:
    """
    Subclasses set `name`, `system_prompt`, and implement `_simulate(payload)`
    for the offline fallback path.
    """

    name = "BaseAgent"
    system_prompt = "You are a helpful cybersecurity analyst."

    def __init__(self, model: str = MODEL):
        self.model = model
        self.client = _get_client()
        self.is_live = self.client is not None

    def run(self, user_prompt: str, payload_for_fallback: dict, max_tokens: int = 1200) -> dict:
        """
        Sends user_prompt to Claude with this agent's system prompt, expecting
        a JSON object back. Returns a parsed dict, always including a
        `_source` field ("llm" or "simulated") and `_raw_text` for logging.
        """
        if self.client is None:
            result = self._simulate(payload_for_fallback)
            result["_source"] = "simulated"
            result["_raw_text"] = json.dumps(result, indent=2)
            return result

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=self.system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            text = "".join(
                block.text for block in response.content if getattr(block, "type", None) == "text"
            )
            parsed = self._extract_json(text)
            if parsed is None:
                parsed = {"analysis": text}
            parsed["_source"] = "llm"
            parsed["_raw_text"] = text
            return parsed
        except Exception as exc:
            result = self._simulate(payload_for_fallback)
            result["_source"] = f"simulated (llm_error: {exc})"
            result["_raw_text"] = json.dumps(result, indent=2)
            return result

    @staticmethod
    def _extract_json(text: str):
        """Best-effort JSON extraction in case the model wraps it in prose or fences."""
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        candidate = fence_match.group(1) if fence_match else text
        brace_match = re.search(r"\{.*\}", candidate, re.DOTALL)
        if not brace_match:
            return None
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            return None

    def _simulate(self, payload: dict) -> dict:
        raise NotImplementedError
