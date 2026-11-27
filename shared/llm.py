"""Shared Claude client. Every sector uses this, so API handling lives in one place."""
from __future__ import annotations

import os
from typing import Callable, Optional

DEFAULT_MODEL = "claude-haiku-5-5"

# Takes the user message text, returns the model's text reply.
ClaudeCaller = Callable[[str], str]


def make_claude_caller(system_prompt: str) -> Optional[ClaudeCaller]:
    """A caller bound to one sector's system prompt, or None if no API key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None

    import anthropic  # imported lazily so tests run without the SDK

    client = anthropic.Anthropic(timeout=10.0, max_retries=1)
    model = os.environ.get("CLAUDE_MODEL", DEFAULT_MODEL)

    def call(user_text: str) -> str:
        message = client.messages.create(
            model=model,
            max_tokens=200,
            system=system_prompt,
            messages=[{"role": "user", "content": user_text}],
        )
        return message.content[0].text

    return call


def strip_code_fences(text: str) -> str:
    """Remove ```json fences some models add around JSON."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    return cleaned.strip()
