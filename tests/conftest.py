import pytest
from typing import Generator, Dict
from fastapi.testclient import TestClient
from app.main import app
from dotenv import load_dotenv
from pathlib import Path


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """
    Configure l'environnement de test une seule fois pour toute la session.
    Charge automatiquement le fichier .env.test.
    """
    test_env_path = Path(__file__).parent / ".env.test"
    
    if test_env_path.exists():
        load_dotenv(test_env_path, override=True)
    
    yield


@pytest.fixture
def env_vars(request) -> Dict[str, str]:
    """
    Fixture pour définir des variables d'environnement spécifiques par test.
    Utilise un marker personnalisé @pytest.mark.env (optionnel).
    """
    marker = request.node.get_closest_marker("env")
    if marker:
        return marker.kwargs
    return {}

@pytest.fixture
def override_env(env_vars, monkeypatch):
    """
    Fixture pour override ponctuel de variables d'environnement.
    À utiliser uniquement dans les tests qui ont besoin d'override.
    """
    for key, value in env_vars.items():
        monkeypatch.setenv(key, str(value))
    
    yield
@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:

    with TestClient(app) as test_client:
        yield test_client
