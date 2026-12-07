
from dotenv import load_dotenv
from langfuse import get_client

# Load credentials from .env
load_dotenv()

# Initialize Langfuse
langfuse = get_client()

# Create a test trace with one span
with langfuse.start_as_current_observation(
    as_type="span",
    name="module-4-connection-test",
    input={"message": "Testing Langfuse connection"}
) as span:
    span.update(
        output={
            "status": "Langfuse is receiving traces successfully"
        }
    )

# Send pending traces
langfuse.flush()

print("Test trace sent successfully!")
