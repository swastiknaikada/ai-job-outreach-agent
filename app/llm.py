"""Swappable LLM provider abstraction.

One function returns a LangChain chat model for the chosen provider.
OpenCode Zen is OpenAI-compatible, so ChatOpenAI works against its base_url.
"""
from langchain_openai import ChatOpenAI

from app.config import OPENCODE_BASE_URL


def get_llm(provider: str, api_key: str, model: str, temperature: float = 0.4):
    if not api_key:
        raise ValueError(f"No API key provided for provider '{provider}'")

    provider = provider.lower()
    if provider == "opencode":
        return ChatOpenAI(
            base_url=OPENCODE_BASE_URL,
            api_key=api_key,
            model=model,
            temperature=temperature,
        )
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(google_api_key=api_key, model=model, temperature=temperature)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(api_key=api_key, model=model, temperature=temperature)
    raise ValueError(f"Unknown provider: {provider}")
