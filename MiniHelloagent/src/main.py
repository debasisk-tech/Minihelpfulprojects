"""Command-line interface & runner for Hello Agent."""
import sys
from pathlib import Path

# Ensure project root is in sys.path so 'src' can always be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import subprocess
from src.utils.config import (
    get_openai_api_key,
    get_gemini_api_key,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_GEMINI_MODEL,
)
from src.tools.data_loader import load_default_datasets
from src.agent.faq_agent import create_faq_agent, ask_faq_agent


def run_cli_loop():
    """Run interactive terminal chat loop over pre-packaged CSV datasets."""
    openai_key = get_openai_api_key()
    gemini_key = get_gemini_api_key()

    if not openai_key and not gemini_key:
        print("ERROR: Neither OPENAI_API_KEY nor GEMINI_API_KEY found in .env.")
        print("Please configure at least one API key in .env.")
        sys.exit(1)

    # Prefer Gemini if available, or fall back to OpenAI
    if gemini_key:
        provider = "gemini"
        api_key = gemini_key
        model_name = DEFAULT_GEMINI_MODEL
    else:
        provider = "openai"
        api_key = openai_key
        model_name = DEFAULT_OPENAI_MODEL

    print("\nLoading pre-packaged datasets from data/...")
    datasets = load_default_datasets()
    if not datasets:
        print("ERROR: No datasets found in data/ directory.")
        sys.exit(1)

    for name, df in datasets.items():
        print(f" - Loaded '{name}' ({len(df)} rows)")

    print(f"\nInitializing Hello Agent (Provider: {provider.upper()}, Model: {model_name})...")
    try:
        agent = create_faq_agent(
            dataframes=list(datasets.values()),
            api_key=api_key,
            provider=provider,
            model_name=model_name,
            verbose=False,
        )
    except Exception as exc:
        print(f"ERROR: Failed to initialize agent: {exc}")
        sys.exit(1)

    print("\n" + "=" * 55)
    print(f"🤖 Hello Agent ({provider.upper()}) is ready! (Type 'exit' or 'q' to quit)")
    print("=" * 55 + "\n")

    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Goodbye!")
                break

            print("Hello Agent is thinking...")
            answer = ask_faq_agent(agent, user_input)
            print(f"\nAgent: {answer}\n" + "-" * 40)
        except (KeyboardInterrupt, EOFError):
            print("\nExiting. Goodbye!")
            break


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        run_cli_loop()
    else:
        app_path = Path(__file__).parent / "app.py"
        print(f"Starting Hello Agent Streamlit UI ({app_path})...")
        print("To launch directly, run: python -m streamlit run src/app.py")
        print("To run terminal mode, run: python src/main.py --cli\n")
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)])


if __name__ == "__main__":
    main()
