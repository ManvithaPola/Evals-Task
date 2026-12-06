
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


def validate_config():

    missing = []

    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")

    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")

    if missing:
        raise ValueError(
            "Missing API keys: " + ", ".join(missing)
        )

    print("API configuration loaded successfully.")
    print("Gemini model:", GEMINI_MODEL)
    print("Groq model:", GROQ_MODEL)


if __name__ == "__main__":
    validate_config()
