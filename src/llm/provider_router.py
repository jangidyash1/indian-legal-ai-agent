"""
Unified Multi-Model Provider Router for Indian Legal AI Agent.
Defaults to 100% free, local open-source models via Ollama (Llama, Gemma, Mistral, Qwen)
while supporting optional BYOK / free-tier connectors for Gemini, OpenAI, and Claude.
"""

import os
from typing import Optional
import litellm


DEFAULT_LOCAL_MODEL = "ollama/llama3.2"  # 100% free, offline via Ollama


def generate_legal_response(
    prompt: str,
    model: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 1200,
) -> str:
    """
    Routes a refined legal prompt to either a local open-source model (Ollama)
    or a configured cloud provider (Gemini free tier / OpenAI / Claude).

    Supported model strings:
      - Local Open-Source (Free & Offline):
          "ollama/llama3.2", "ollama/gemma2", "ollama/mistral", "ollama/qwen2.5"
      - Cloud Providers (Requires API Key in env):
          "gemini/gemini-2.5-flash"       (uses GEMINI_API_KEY - free tier available)
          "openai/gpt-4o-mini"            (uses OPENAI_API_KEY)
          "anthropic/claude-3-5-sonnet-latest" (uses ANTHROPIC_API_KEY)
    """
    selected_model = model or os.getenv("LEGAL_AGENT_MODEL", DEFAULT_LOCAL_MODEL)

    # Enforce local-only guard if strict privacy mode is enabled
    if os.getenv("STRICT_LOCAL_ONLY", "true").lower() == "true":
        if not selected_model.startswith("ollama/"):
            raise PermissionError(
                f"Blocked external model '{selected_model}' because STRICT_LOCAL_ONLY=true. "
                "Use an 'ollama/<model>' open-source model or set STRICT_LOCAL_ONLY=false."
            )

    response = litellm.completion(
        model=selected_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an Indian legal assistant. Rely strictly on provided context "
                    "and verified Indian citations (SCC, AIR, INSC). Never invent case law."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()
