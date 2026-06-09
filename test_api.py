import pytest
import requests
import time

# Assumes the app is running locally or in a CI service container on port 5000
BASE_URL = "http://localhost:5000"

def test_health_check():
    """Ensures the app is up and connected to Redis."""
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    assert response.json()["redis"] == "connected"

def test_simulation_math():
    """Ensures the physics engine returns the correct payload."""
    payload = {
        "t_initial": 100,
        "t_env": 20,
        "k": 0.1,
        "time_steps": 5
    }
    response = requests.post(f"{BASE_URL}/simulate", json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert data["source"] == "calculation"
    assert len(data["data"]) == 5
    assert data["data"][0] == 100.0  # Time 0 should be initial temp

def test_simulation_caching():
    """Ensures Redis successfully caches the second request."""
    payload = {
        "t_initial": 500,
        "t_env": 25,
        "k": 0.05,
        "time_steps": 3
    }
    # First request: should be calculated
    resp1 = requests.post(f"{BASE_URL}/simulate", json=payload)
    assert resp1.json()["source"] == "calculation"
    
    # Second request: should be pulled instantly from Redis
    resp2 = requests.post(f"{BASE_URL}/simulate", json=payload)
    assert resp2.json()["source"] == "cache"