
from openai import OpenAI
import sys
from pathlib import Path

# Make project root accessible
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from config import (
    GEMINI_API_KEY,
    GROQ_API_KEY,
    GEMINI_MODEL,
    GROQ_MODEL
)


# Gemini client
gemini_client = OpenAI(
    api_key=GEMINI_API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=120.0
)


# Groq client
groq_client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
    timeout=120.0
)


def generate_response(provider, prompt):

    provider = provider.lower()

    if provider == "gemini":
        client = gemini_client
        model = GEMINI_MODEL

    elif provider == "groq":
        client = groq_client
        model = GROQ_MODEL

    else:
        raise ValueError(
            "Provider must be either 'gemini' or 'groq'"
        )

    try:
        print(f"\nSending request to {provider.upper()}...")
        print("Model:", model)

        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_tokens=4096
        )

        answer = response.choices[0].message.content

        if not answer:
            raise ValueError("Model returned an empty response")

        return {
            "provider": provider,
            "model": model,
            "response": answer,
            "usage": (
                response.usage.model_dump()
                if response.usage else {}
            ),
            "status": "success"
        }

    except Exception as error:
        print(f"{provider.upper()} API error: {error}")

        return {
            "provider": provider,
            "model": model,
            "response": None,
            "usage": {},
            "status": "failed",
            "error": str(error)
        }
