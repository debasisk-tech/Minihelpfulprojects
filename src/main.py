"""Main entry point for MiniHelloagent."""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def main():
    print("Welcome to MiniHelloagent!")
    print("CSV Question-Answering Agent setup initialized.")


if __name__ == "__main__":
    main()
