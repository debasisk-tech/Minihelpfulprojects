"""Command-line interface & runner for Hello Agent."""
import sys
import subprocess
from pathlib import Path
from src.utils.config import get_openai_api_key, DEFAULT_MODEL_NAME
from src.tools.data_loader import load_default_datasets
from src.agent.faq_agent import create_faq_agent, ask_faq_agent


def run_cli_loop():
    """Run interactive terminal chat loop over pre-packaged CSV datasets."""
    api_key = get_openai_api_key()
    if not api_key:
        print("ERROR: OPENAI_API_KEY is not set in .env. Please set it to proceed.")
        sys.exit(1)

    print("\nLoading pre-packaged datasets from data/...")
    datasets = load_default_datasets()
    if not datasets:
        print("ERROR: No datasets found in data/ directory.")
        sys.exit(1)

    for name, df in datasets.items():
        print(f" - Loaded '{name}' ({len(df)} rows)")

    print(f"\nInitializing Hello Agent ({DEFAULT_MODEL_NAME})...")
    agent = create_faq_agent(
        dataframes=list(datasets.values()),
        api_key=api_key,
        model_name=DEFAULT_MODEL_NAME,
        verbose=False,
    )

    print("\n" + "=" * 50)
    print("🤖 Hello Agent is ready! (Type 'exit' or 'q' to quit)")
    print("=" * 50 + "\n")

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
        print("To launch directly, run: streamlit run src/app.py")
        print("To run terminal mode, run: python src/main.py --cli\n")
        subprocess.run(["streamlit", "run", str(app_path)])


if __name__ == "__main__":
    main()
