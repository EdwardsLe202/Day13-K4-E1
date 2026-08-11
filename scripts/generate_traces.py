import os
import sys
import uuid
import random
from dotenv import load_dotenv

# Ensure app module can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.agent import LabAgent
from app.tracing import get_langfuse_client

def main():
    # Load environment variables
    load_dotenv()

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")

    if not public_key or not secret_key:
        print("Error: LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY is not set in .env")
        sys.exit(1)

    agent = LabAgent()
    client = get_langfuse_client()

    labels = ["production", "candidate"]
    features = ["qa", "monitoring", "troubleshooting"]
    questions = [
        "What is the system latency?",
        "How do I trace an error?",
        "Why is the database slow?",
        "Explain prompt versioning",
        "What is the refund policy?",
    ]

    print("Generating 10 traces...")
    for i in range(10):
        label = random.choice(labels)
        os.environ["LANGFUSE_PROMPT_LABEL"] = label
        
        user_id = f"user-{random.randint(1, 5)}"
        session_id = f"session-{uuid.uuid4().hex[:8]}"
        feature = random.choice(features)
        question = random.choice(questions)
        
        print(f"[{i+1}/10] Generating trace (label={label}, feature={feature})")
        
        try:
            agent.run(
                user_id=user_id,
                feature=feature,
                session_id=session_id,
                message=question
            )
        except Exception as e:
            print(f"Error generating trace: {e}")

    print("Flushing Langfuse client...")
    client.flush()
    print("Done! Check your Langfuse dashboard for the generated traces.")

if __name__ == "__main__":
    main()
