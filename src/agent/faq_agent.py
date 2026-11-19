"""LangChain DataFrame Agent implementation for CSV Q&A."""
from typing import Any
import pandas as pd
from langchain_openai import ChatOpenAI
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent

from src.agent.prompts import STRICT_DATA_SYSTEM_PROMPT
from src.utils.config import (
    DEFAULT_OPENAI_MODEL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_TEMPERATURE,
    FALLBACK_NOT_FOUND_MESSAGE,
)


def create_faq_agent(
    dataframes: list[pd.DataFrame],
    api_key: str,
    provider: str = "openai",
    model_name: str | None = None,
    temperature: float = DEFAULT_TEMPERATURE,
    verbose: bool = True,
) -> Any:
    """Create a LangChain Pandas DataFrame agent supporting OpenAI and Gemini."""
    if not dataframes:
        raise ValueError("At least one DataFrame must be provided to create the agent.")

    if not api_key:
        raise ValueError(f"An API key is required to initialize the {provider.upper()} agent.")

    provider_lower = provider.lower()

    if provider_lower == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        chosen_model = model_name or DEFAULT_GEMINI_MODEL
        llm = ChatGoogleGenerativeAI(
            model=chosen_model,
            temperature=temperature,
            google_api_key=api_key,
        )
        agent = create_pandas_dataframe_agent(
            llm=llm,
            df=dataframes if len(dataframes) > 1 else dataframes[0],
            verbose=verbose,
            allow_dangerous_code=True,
        )
    else:
        # Default: OpenAI
        chosen_model = model_name or DEFAULT_OPENAI_MODEL
        llm = ChatOpenAI(
            model=chosen_model,
            temperature=temperature,
            api_key=api_key,
        )
        agent = create_pandas_dataframe_agent(
            llm=llm,
            df=dataframes if len(dataframes) > 1 else dataframes[0],
            verbose=verbose,
            agent_type="openai-functions",
            allow_dangerous_code=True,
        )

    return agent


def ask_faq_agent(agent: Any, question: str) -> str:
    """Query the LangChain DataFrame agent with the strict data-only system prompt."""
    if not question or not question.strip():
        return "Please provide a question."

    prompt_with_question = f"{STRICT_DATA_SYSTEM_PROMPT}\n\nQuestion: {question.strip()}"

    try:
        response = agent.invoke({"input": prompt_with_question})
        if isinstance(response, dict) and "output" in response:
            return response["output"]
        return str(response)
    except Exception as exc:
        err_str = str(exc)
        if "429" in err_str or "credits remaining" in err_str or "insufficient_quota" in err_str:
            return (
                "⚠️ **OpenAI Quota Exceeded (Error 429)**: The configured OpenAI API key has no remaining "
                "credits on platform.openai.com. Please check your billing or use a Gemini API key."
            )
        return f"Error executing query: {exc}"
