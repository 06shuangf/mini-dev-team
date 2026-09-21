"""LLM factory shared by all four agents."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel


def make_llm(settings, temperature: float = 0.2) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.glm_model,
        api_key=settings.glm_api_key,
        base_url=settings.glm_base_url,
        temperature=temperature,
    )
