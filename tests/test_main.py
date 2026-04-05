import pytest
from fastapi.testclient import TestClient
from app.main import app
import os
from unittest.mock import patch, MagicMock

client = TestClient(app)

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
