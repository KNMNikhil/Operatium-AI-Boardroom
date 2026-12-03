from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL, OPENROUTER_API_KEY, OPENROUTER_MODEL


def build_llm(temperature: float = 0.6):
    """Local Ollama model, falling back to OpenRouter when a key is configured."""
    from langchain_ollama import ChatOllama

    primary = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=temperature,
        num_ctx=8192,
    )
    if not OPENROUTER_API_KEY:
        return primary

    from langchain_openai import ChatOpenAI

    fallback = ChatOpenAI(
        model=OPENROUTER_MODEL,
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
        temperature=temperature,
        max_retries=2,
        streaming=True,
    )
    return primary.with_fallbacks([fallback])
