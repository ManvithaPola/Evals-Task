
from dotenv import load_dotenv
from langfuse import get_client

# Load credentials from the project's .env file
load_dotenv()

# Initialize the Langfuse client
langfuse = get_client()


def get_langfuse_client():
    """Return the shared Langfuse client."""
    return langfuse


def flush_traces():
    """Send pending traces to Langfuse."""
    langfuse.flush()
