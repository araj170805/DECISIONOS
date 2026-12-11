from langchain_core.language_models import BaseChatModel
from app.core.config import get_settings


class LLMConfigurationError(RuntimeError):
    """Raised when no LLM provider API key is configured."""


def get_chat_model(temperature: float = 0.1) -> tuple[BaseChatModel, str]:
    settings = get_settings()
    provider = settings.active_ai_provider
    if provider == "gemini" and settings.GOOGLE_API_KEY:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=temperature,
        )
        return llm, f"gemini/{settings.GEMINI_MODEL}"

    if provider == "openai" and settings.OPENAI_API_KEY:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=temperature,
        )
        return llm, f"openai/{settings.OPENAI_MODEL}"

    raise LLMConfigurationError(
        "No LLM API key is configured. Set GOOGLE_API_KEY (Gemini) or OPENAI_API_KEY (OpenAI) in backend .env."
    )
