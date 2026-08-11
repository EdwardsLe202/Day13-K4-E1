import os
import sys
from dotenv import load_dotenv
from langfuse import Langfuse

def main():
    # Load environment variables
    load_dotenv()

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    if not public_key or not secret_key:
        print("Error: LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY is not set in .env")
        sys.exit(1)

    print("Initializing Langfuse client...")
    client = Langfuse(public_key=public_key, secret_key=secret_key, host=host)

    prompt_name = os.getenv("LANGFUSE_PROMPT_NAME", "day13-chat")
    base_prompt = "Feature={{feature}}\nDocs={{docs}}\nQuestion={{message}}"
    
    # Version 2 candidate adds a system instruction
    candidate_prompt = "You are a helpful assistant.\n" + base_prompt

    print(f"Creating prompt '{prompt_name}' v1 (labels: baseline, production)...")
    client.create_prompt(
        name=prompt_name,
        prompt=base_prompt,
        labels=["baseline", "production"],
        type="text",
        commit_message="Initial baseline prompt"
    )

    print(f"Creating prompt '{prompt_name}' v2 (label: candidate)...")
    client.create_prompt(
        name=prompt_name,
        prompt=candidate_prompt,
        labels=["candidate"],
        type="text",
        commit_message="Candidate prompt with assistant instruction"
    )

    print("Successfully created prompt versions on Langfuse.")
    print("Please check the Langfuse dashboard to verify.")

if __name__ == "__main__":
    main()
