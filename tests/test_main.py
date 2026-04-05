import pytest
from fastapi.testclient import TestClient
from app.main import app
import os
from unittest.mock import patch, MagicMock

client = TestClient(app)

@patch("app.main.ApifyClient")
def test_profile_overview_success(mock_apify_client):
    os.environ["APIFY_TOKEN"] = "test_token"

    mock_actor = MagicMock()
    mock_actor.call.return_value = {"defaultDatasetId": "dataset_123"}

    mock_dataset = MagicMock()
    mock_dataset.iterate_items.return_value = iter([{
        "username": "test_user",
        "fullName": "Test User",
        "followersCount": 100,
        "followsCount": 50,
        "postsCount": 10,
        "latestPosts": [
            {"url": "https://instagram.com/p/1"},
            {"url": "https://instagram.com/p/2"}
        ]
    }])

    mock_client_instance = mock_apify_client.return_value
    mock_client_instance.actor.return_value = mock_actor
    mock_client_instance.dataset.return_value = mock_dataset

    response = client.post("/profile-overview", json={"username": "test_user"})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["profile"]["username"] == "test_user"
    assert data["extracted_post_urls"] == ["https://instagram.com/p/1", "https://instagram.com/p/2"]

@patch("app.main.ApifyClient")
def test_full_profile_analysis_success(mock_apify_client):
    os.environ["APIFY_TOKEN"] = "test_token"

    mock_actor_instance = MagicMock()
    # We will simulate the returns sequentially for the two actor calls
    mock_actor_instance.call.side_effect = [
        {"defaultDatasetId": "dataset_1"},
        {"defaultDatasetId": "dataset_2"}
    ]

    mock_dataset_instance = MagicMock()
    # Simulate the returns sequentially for the two dataset iterates
    mock_dataset_instance.iterate_items.side_effect = [
        # Dataset 1: Profile overview
        iter([{
            "username": "test_user",
            "fullName": "Test User",
            "followersCount": 100,
            "followsCount": 50,
            "postsCount": 10,
            "latestPosts": [
                {"url": "https://instagram.com/p/1"},
            ]
        }]),
        # Dataset 2: Posts detailed data
        iter([{
            "id": "post_1",
            "url": "https://instagram.com/p/1",
            "type": "Video",
            "timestamp": "2026-04-02T04:05:31.000Z",
            "caption": "Test caption",
            "likesCount": 16,
            "commentsCount": 1,
            "videoViewCount": 124,
            "videoPlayCount": 269,
            "firstComment": "First comment text",
            "latestComments": [
                {"text": "First comment text"}
            ]
        }])
    ]

    mock_client_instance = mock_apify_client.return_value
    mock_client_instance.actor.return_value = mock_actor_instance
    mock_client_instance.dataset.return_value = mock_dataset_instance

    response = client.post("/full-profile-analysis", json={"username": "test_user"})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["profile"]["username"] == "test_user"
    assert len(data["posts_metadata"]) == 1

    post_meta = data["posts_metadata"][0]
    assert post_meta["id"] == "post_1"
    assert "First comment text" in post_meta["extracted_comments"]

@patch("app.main.ApifyClient")
def test_tiktok_profile_analysis_success(mock_apify_client):
    os.environ["APIFY_TOKEN"] = "test_token"

    mock_actor_instance = MagicMock()
    mock_actor_instance.call.side_effect = [
        {"defaultDatasetId": "dataset_tiktok_profile"},
        {"defaultDatasetId": "dataset_tiktok_comments"}
    ]

    mock_dataset_instance = MagicMock()
    mock_dataset_instance.iterate_items.side_effect = [
        # Dataset 1: TikTok profile posts
        iter([{
            "authorMeta": {
                "avatar": "https://avatar.url",
                "name": "matheria.atelier",
                "fans": 1500,
                "following": 20,
                "heart": 10000
            },
            "text": "TikTok Caption",
            "diggCount": 69,
            "playCount": 1539,
            "commentCount": 4,
            "createTimeISO": "2026-04-05T01:51:10.000Z",
            "webVideoUrl": "https://www.tiktok.com/@matheria.atelier/video/123456"
        }]),
        # Dataset 2: TikTok comments
        iter([{
            "text": "Great video!",
            "videoWebUrl": "https://www.tiktok.com/@matheria.atelier/video/123456"
        }])
    ]

    mock_client_instance = mock_apify_client.return_value
    mock_client_instance.actor.return_value = mock_actor_instance
    mock_client_instance.dataset.return_value = mock_dataset_instance

    response = client.post("/tiktok-profile-analysis", json={"username": "matheria.atelier"})

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["profile"]["username"] == "matheria.atelier"
    assert data["profile"]["followersCount"] == 1500
    assert data["profile"]["totalLikes"] == 10000
    assert len(data["posts_metadata"]) == 1

    post_meta = data["posts_metadata"][0]
    assert post_meta["id"] == "123456"
    assert "Great video!" in post_meta["extracted_comments"]

def test_start_scrape_no_token():
    # Make sure APIFY_TOKEN is not set
    if "APIFY_TOKEN" in os.environ:
        del os.environ["APIFY_TOKEN"]

    response = client.post("/start-scrape", json={"profile_url": "https://www.instagram.com/test/"})
    assert response.status_code == 500
    assert response.json() == {"detail": "APIFY_TOKEN is not set"}

@patch("app.main.ApifyClient")
def test_start_scrape_success(mock_apify_client):
    os.environ["APIFY_TOKEN"] = "test_token"

    # Mock the actor call
    mock_actor = MagicMock()
    mock_actor.call.return_value = {"id": "test_run_id"}
    mock_client_instance = mock_apify_client.return_value
    mock_client_instance.actor.return_value = mock_actor

    response = client.post("/start-scrape", json={"profile_url": "https://www.instagram.com/test/"})

    assert response.status_code == 200
    assert response.json() == {"status": "started", "run_id": "test_run_id"}

def test_webhook_no_dataset_id():
    response = client.post("/webhook", json={"resource": {}})
    assert response.status_code == 400
    assert response.json() == {"detail": "Missing defaultDatasetId in webhook payload"}

def test_webhook_no_token():
    if "APIFY_TOKEN" in os.environ:
        del os.environ["APIFY_TOKEN"]

    response = client.post("/webhook", json={"resource": {"defaultDatasetId": "dataset_123"}})
    assert response.status_code == 500
    assert response.json() == {"detail": "APIFY_TOKEN is not set"}

@patch("app.main.ApifyClient")
def test_webhook_success(mock_apify_client):
    os.environ["APIFY_TOKEN"] = "test_token"

    mock_dataset = MagicMock()
    mock_list_items = MagicMock()
    mock_list_items.items = [{"id": 1}, {"id": 2}]
    mock_dataset.list_items.return_value = mock_list_items

    mock_client_instance = mock_apify_client.return_value
    mock_client_instance.dataset.return_value = mock_dataset

    response = client.post("/webhook", json={"resource": {"defaultDatasetId": "dataset_123"}})

    assert response.status_code == 200
    assert response.json() == {"status": "processed", "items_count": 2}
