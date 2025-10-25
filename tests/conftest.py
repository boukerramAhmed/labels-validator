import pytest
import os
from typing import Generator, Dict
from fastapi.testclient import TestClient
from app.main import app
from dotenv import load_dotenv
from pathlib import Path
from app.settings import get_settings


@pytest.fixture
def load_env(request):
    """Load a .env file dynamically before each test with proper cleanup."""
    env_file = getattr(request, "param")
    env_path = Path(__file__).parent / env_file
    
    original_env = {}
    env_vars_to_track = [
        'WEBHOOK_VERSION', 'TEAM_DEV', 'LABELS_TO_ADD', 
        'LABEL_PREFIX', 'LABEL_SUFFIX', 'LABEL_REGEX'
    ]
    for var in env_vars_to_track:
        original_env[var] = os.environ.get(var)
    
    try:
        if env_path.exists():
            load_dotenv(env_path, override=True)
            print(f"Loaded environment from {env_path}")
        else:
            print(f"No .env found at {env_path}")
            for var in env_vars_to_track:
                if var in os.environ:
                    del os.environ[var]
        get_settings.cache_clear()
        yield
    finally:
        for var in env_vars_to_track:
            if original_env[var] is not None:
                os.environ[var] = original_env[var]
            elif var in os.environ:
                del os.environ[var]
        get_settings.cache_clear()


@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:
    """Test client fixture with proper isolation."""
    with TestClient(app) as test_client:
        yield test_client

