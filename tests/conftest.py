import pytest
from typing import Generator, Dict
from fastapi.testclient import TestClient
from app.main import app
from dotenv import load_dotenv
from pathlib import Path
import os 


@pytest.fixture
def load_env(request):
    """Load a .env file dynamically before each test."""
    env_file = getattr(request, "param", ".env.test")
    env_path = Path(__file__).parent / env_file

    if env_path.exists():
        load_dotenv(env_path, override=True)
        print(f"Loaded environment from {env_path}")
    else:
        print(f"No .env found at {env_path}")
    from app.settings import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()

    
@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:

    with TestClient(app) as test_client:
        yield test_client


