import os
import sys
import json
from fastapi.testclient import TestClient
from app.main import app

def main():
    token = os.getenv("APIFY_TOKEN")
    if not token:
        print("Error: Please set the APIFY_TOKEN environment variable.")
        print("Usage: APIFY_TOKEN=your_token python run_real_test.py [username]")
        sys.exit(1)

    # Use the username provided as an argument, or default to the one from your example
    username = sys.argv[1] if len(sys.argv) > 1 else "bulebarbie_official"

    print(f"Starting real test for username: {username}")
    print("Please wait, the Apify Actors might take some time to run...\n")

    client = TestClient(app)
    response = client.post("/full-profile-analysis", json={"username": username})

    if response.status_code == 200:
        print("Success! Here is the full profile analysis data:\n")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Failed with status code {response.status_code}:")
        print(response.text)

if __name__ == "__main__":
    main()
