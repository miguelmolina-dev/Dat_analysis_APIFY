# Social Network Scraper API

This is an API to trigger data scraping from social networks via Apify and receive the processed results. It is built with FastAPI and designed to be deployed to Google Cloud Run.

## Local Setup

1. **Clone the repository:**

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables:**
   Set the required environment variables:
   - `APIFY_TOKEN`: Your Apify API token.
   - `WEBHOOK_URL` (optional): Set to your local test webhook URL, or later to your Cloud Run URL.

5. **Run the Application locally:**
   ```bash
   uvicorn app.main:app --reload --port 8080
   ```
   The API docs will be available at `http://localhost:8080/docs`.

## Testing

To run the unit tests:
```bash
pytest tests/
```

## Deployment to Google Cloud Run

1. **Authenticate with Google Cloud:**
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```

2. **Build and Deploy using Google Cloud CLI:**
   ```bash
   gcloud run deploy scraper-api \
     --source . \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars APIFY_TOKEN="your_apify_token"
   ```
   *(Note: For production, it is recommended to use Google Secret Manager for the `APIFY_TOKEN` rather than plain text environment variables.)*

3. **Update Webhook URL:**
   Once deployed, update the service with the newly generated Cloud Run URL to be used as the webhook callback:
   ```bash
   gcloud run services update scraper-api \
     --region us-central1 \
     --set-env-vars WEBHOOK_URL="https://your-new-cloud-run-url.a.run.app/webhook"
   ```
