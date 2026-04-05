from fastapi import FastAPI, BackgroundTasks, Request, HTTPException
from apify_client import ApifyClient
from pydantic import BaseModel, HttpUrl
import os

app = FastAPI(title="Social Network Scraper API", description="API to trigger social network scraping via Apify.")

class ScrapeRequest(BaseModel):
    profile_url: HttpUrl

class ProfileOverviewRequest(BaseModel):
    username: str

class FullAnalysisRequest(BaseModel):
    username: str

@app.post("/profile-overview")
def get_profile_overview(request_data: ProfileOverviewRequest):
    apify_token = os.getenv("APIFY_TOKEN")
    if not apify_token:
        raise HTTPException(status_code=500, detail="APIFY_TOKEN is not set")

    client = ApifyClient(apify_token)

    # Prepare the Actor input
    run_input = { "usernames": [request_data.username] }

    # Run the Actor and wait for it to finish
    try:
        run = client.actor("bGApZ3CtTxA9fv2rl").call(run_input=run_input)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Apify actor call failed: {str(e)}")

    # Fetch results from the dataset
    results = list(client.dataset(run["defaultDatasetId"]).iterate_items())

    if not results:
        raise HTTPException(status_code=404, detail="No data found for the given username")

    # The result usually contains one item per profile
    profile_data = results[0]

    # Extract temporary post URLs
    latest_posts = profile_data.get("latestPosts", [])
    post_urls = [post.get("url") for post in latest_posts if "url" in post]

    return {
        "status": "success",
        "profile": {
            "username": profile_data.get("username"),
            "fullName": profile_data.get("fullName"),
            "followersCount": profile_data.get("followersCount"),
            "followsCount": profile_data.get("followsCount"),
            "postsCount": profile_data.get("postsCount")
        },
        "extracted_post_urls": post_urls,
        "raw_data": profile_data
    }

@app.post("/full-profile-analysis")
def get_full_profile_analysis(request_data: FullAnalysisRequest):
    apify_token = os.getenv("APIFY_TOKEN")
    if not apify_token:
        raise HTTPException(status_code=500, detail="APIFY_TOKEN is not set")

    client = ApifyClient(apify_token)

    # 1. Fetch Profile Overview to get the post URLs
    run_input_1 = { "usernames": [request_data.username] }
    try:
        run_1 = client.actor("bGApZ3CtTxA9fv2rl").call(run_input=run_input_1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Apify profile actor call failed: {str(e)}")

    results_1 = list(client.dataset(run_1["defaultDatasetId"]).iterate_items())
    if not results_1:
        raise HTTPException(status_code=404, detail="No profile data found for the given username")

    profile_data = results_1[0]

    latest_posts = profile_data.get("latestPosts", [])
    post_urls = [post.get("url") for post in latest_posts if "url" in post]

    if not post_urls:
        return {
            "status": "success",
            "profile": {
                "username": profile_data.get("username"),
                "followersCount": profile_data.get("followersCount")
            },
            "posts_metadata": [],
            "message": "No posts found to analyze."
        }

    # 2. Fetch detailed metadata for the extracted post URLs
    run_input_2 = {
        "directUrls": post_urls,
        "resultsType": "posts",
        "resultsLimit": 200,
        "onlyPostsNewerThan": None,
        "search": None,
        "searchType": "hashtag",
        "searchLimit": 1,
        "addParentData": False,
    }

    try:
        run_2 = client.actor("shu8hvrXbJbY3Eb9W").call(run_input=run_input_2)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Apify posts actor call failed: {str(e)}")

    posts_raw_data = list(client.dataset(run_2["defaultDatasetId"]).iterate_items())

    # 3. Process the metadata for data analysis
    processed_posts = []
    for post in posts_raw_data:
        # Extract comment text to get insight into reactions
        comments_text = []
        if post.get("firstComment"):
            comments_text.append(post.get("firstComment"))

        for comment in post.get("latestComments", []):
            if comment.get("text"):
                comments_text.append(comment.get("text"))

        processed_post = {
            "id": post.get("id"),
            "url": post.get("url"),
            "type": post.get("type"),
            "timestamp": post.get("timestamp"),
            "caption": post.get("caption"),
            "likesCount": post.get("likesCount", 0),
            "commentsCount": post.get("commentsCount", 0),
            "videoViewCount": post.get("videoViewCount"),
            "videoPlayCount": post.get("videoPlayCount"),
            "extracted_comments": comments_text
        }
        processed_posts.append(processed_post)

    return {
        "status": "success",
        "profile": {
            "username": profile_data.get("username"),
            "fullName": profile_data.get("fullName"),
            "followersCount": profile_data.get("followersCount"),
            "followsCount": profile_data.get("followsCount"),
            "postsCount": profile_data.get("postsCount")
        },
        "posts_metadata": processed_posts
    }

@app.post("/tiktok-profile-analysis")
def get_tiktok_profile_analysis(request_data: FullAnalysisRequest):
    apify_token = os.getenv("APIFY_TOKEN")
    if not apify_token:
        raise HTTPException(status_code=500, detail="APIFY_TOKEN is not set")

    client = ApifyClient(apify_token)

    # 1. Fetch Profile Overview & Posts
    run_input_1 = {
        "profiles": [request_data.username],
        "resultsPerPage": 30,
        "profileScrapeSections": ["videos"],
        "profileSorting": "latest"
    }
    try:
        run_1 = client.actor("GdWCkxBtKWOsKjdch").call(run_input=run_input_1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Apify TikTok profile actor call failed: {str(e)}")

    posts_raw_data = list(client.dataset(run_1["defaultDatasetId"]).iterate_items())
    if not posts_raw_data:
        raise HTTPException(status_code=404, detail="No TikTok data found for the given username")

    post_urls = [post.get("webVideoUrl") for post in posts_raw_data if post.get("webVideoUrl")]

    comments_map = {}
    if post_urls:
        # 2. Fetch comments for those specific video URLs
        run_input_2 = {
            "postURLs": post_urls,
            "commentsPerPost": 50,
            "maxRepliesPerComment": 0
        }
        try:
            run_2 = client.actor("BDec00yAmCm1QbMEI").call(run_input=run_input_2)
            comments_raw_data = list(client.dataset(run_2["defaultDatasetId"]).iterate_items())

            # Map comments to their respective video URL
            for comment in comments_raw_data:
                v_url = comment.get("videoWebUrl")
                text = comment.get("text")
                if v_url and text:
                    if v_url not in comments_map:
                        comments_map[v_url] = []
                    comments_map[v_url].append(text)
        except Exception as e:
            # If comment fetching fails, we can still return post data
            print(f"Warning: Failed to fetch TikTok comments. Error: {str(e)}")

    # 3. Process the metadata
    processed_posts = []
    # Grab basic profile info from the first post
    first_post = posts_raw_data[0]

    # Extract nested authorMeta if it exists
    author_meta = first_post.get("authorMeta")
    if isinstance(author_meta, dict):
        full_name = author_meta.get("name", request_data.username)
        avatar = author_meta.get("avatar")
        followers_count = author_meta.get("fans", 0)
        follows_count = author_meta.get("following", 0)
        total_likes = author_meta.get("heart", 0)
    else:
        # Fallback to flattened keys if they exist that way
        full_name = first_post.get("authorMeta.name", request_data.username)
        avatar = first_post.get("authorMeta.avatar")
        followers_count = first_post.get("authorMeta.fans", 0)
        follows_count = first_post.get("authorMeta.following", 0)
        total_likes = first_post.get("authorMeta.heart", 0)

    profile_info = {
        "username": request_data.username,
        "fullName": full_name,
        "avatar": avatar,
        "followersCount": followers_count,
        "followsCount": follows_count,
        "totalLikes": total_likes
    }

    for post in posts_raw_data:
        v_url = post.get("webVideoUrl")
        processed_post = {
            "id": v_url.split("/")[-1] if v_url else None,
            "url": v_url,
            "type": "Video",
            "timestamp": post.get("createTimeISO"),
            "caption": post.get("text"),
            "likesCount": post.get("diggCount", 0),
            "commentsCount": post.get("commentCount", 0),
            "videoViewCount": post.get("playCount", 0),
            "videoPlayCount": post.get("playCount", 0),
            "shareCount": post.get("shareCount", 0),
            "collectCount": post.get("collectCount", 0),
            "duration": post.get("videoMeta.duration", 0),
            "extracted_comments": comments_map.get(v_url, [])
        }
        processed_posts.append(processed_post)

    return {
        "status": "success",
        "profile": profile_info,
        "posts_metadata": processed_posts
    }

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
