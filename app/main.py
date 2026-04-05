from fastapi import FastAPI, BackgroundTasks, Request, HTTPException
from apify_client import ApifyClient
from pydantic import BaseModel, HttpUrl
import os

app = FastAPI(title="Social Network Scraper API", description="API to trigger social network scraping via Apify.")

class ScrapeRequest(BaseModel):
    profile_url: HttpUrl

@app.post("/start-scrape")
async def trigger_scraping(request_data: ScrapeRequest):
    # 1. Logic: Start the Apify Actor
    apify_token = os.getenv("APIFY_TOKEN")
    if not apify_token:
        raise HTTPException(status_code=500, detail="APIFY_TOKEN is not set")

    client = ApifyClient(apify_token)

    # Use the WEBHOOK_URL environment variable to tell Apify where to send data.
    # Default is the Cloud Run URL or a placeholder if not set.
    webhook_url = os.getenv("WEBHOOK_URL", "https://your-cloud-run-url.com/webhook")

    run = client.actor("apify/instagram-scraper").call(
        run_input={"urls": [{"url": str(request_data.profile_url)}]},
        # 2. Logic: Tell Apify where to send data when finished
        webhooks=[{
            "event_types": ["RUN.SUCCEEDED"],
            "request_url": webhook_url
        }]
    )
    return {"status": "started", "run_id": run.get("id")}

@app.post("/webhook")
async def receive_data(request: Request):
    # 3. Logic: This is called by Apify automatically
    data = await request.json()
    resource = data.get("resource", {})
    resource_id = resource.get("defaultDatasetId")

    if not resource_id:
        raise HTTPException(status_code=400, detail="Missing defaultDatasetId in webhook payload")

    apify_token = os.getenv("APIFY_TOKEN")
    if not apify_token:
        raise HTTPException(status_code=500, detail="APIFY_TOKEN is not set")

    client = ApifyClient(apify_token)

    # Fetch actual results from the dataset
    results = client.dataset(resource_id).list_items().items

    # 4. Logic: Perform your internal data analysis here
    print(f"Analyzing {len(results)} items...")

    # In a real app, you would process this data and store it or forward it.

    return {"status": "processed", "items_count": len(results)}
