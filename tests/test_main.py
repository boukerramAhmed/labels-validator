import pytest
import json
import base64
from fastapi.testclient import TestClient
from app.main import app, create_patch, should_mutate_pod, get_labels_to_add, check_prefix,check_suffix
from httpx import AsyncClient
import pytest
client = TestClient(app)


def test_health_endpoint(client):
    
    
    """Test du endpoint de santé."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_create_patch():
    """Test de la création de patch JSON."""
    labels = {"test-label": "test-value", "another/label": "another-value"}
    patch = create_patch(labels)
    decoded_patch = json.loads(base64.b64decode(patch).decode())
    assert len(decoded_patch) == 2
    assert decoded_patch[0]["op"] == "add"
    assert decoded_patch[0]["path"] == "/metadata/labels/test-label"
    assert decoded_patch[0]["value"] == "test-value"
    assert decoded_patch[1]["path"] == "/metadata/labels/another~1label"
    
    
@pytest.mark.parametrize("namespace_value,is_mutate",[
    ("kube-system", False),
    ("kube-public", False),
])
def test_should_mutate_pod_system_namespace(namespace_value,is_mutate):
    assert should_mutate_pod({"namespace": namespace_value}) == is_mutate


@pytest.mark.parametrize("key,value,is_mutate",[
    ("auto-labeled","true", False),
    ("app","test-app", True),
])
def test_should_mutate_pod_already_labeled(key,value,is_mutate):
    pod_spec = {
        "namespace": "default",
        "object": {
            "metadata": {
                "labels": {key: value}
            }
        }
    }
    assert  should_mutate_pod(pod_spec) == is_mutate


def test_get_labels_to_add():
    """Test de la génération des labels à ajouter."""
    pod_spec = {
        "namespace": "test-namespace",
        "object": {
            "metadata": {
                "annotations": {"app": "test-app"}
            }
        }
    }
    
    labels = get_labels_to_add(pod_spec)
    # assert labels["auto-labeled"] == "true"
    # assert labels["webhook-version"] == "1.0.2"
    # assert labels["auto-namespace"] == "test-namespace"
    # assert labels["auto-app"] == "test-app"

@pytest.mark.parametrize("key,value,prefix,is_valid",[
    ("auto-labeled","true","mutator", False),
    ("app","test-app", "mutator",False),
    ("team","develop", "mutator",False),
    ("mutator-team","develop", "mutator",True),
    ("mutator-app","develop", "mutator",True),
    ("mutator-app","develop", "departement",False),
    ("departement-app","develop", "departement",True),

])
def test_labels_prefix(key,value,prefix,is_valid):
    pod_spec = {
        "namespace": "test-namespace",
        "object": {
            "metadata": {
                "annotations": {"app": "test-app"},
                "labels": {
                    key: value
                }
                
            }
        }
    }
    is_valid_label,k = check_prefix(labels=pod_spec.get("object", {}).get("metadata", {}).get("labels", {}),prefix=prefix)
    assert  is_valid_label == is_valid
    _key = k if not is_valid_label else None
    assert k == _key

@pytest.mark.parametrize("key,value,suffix,is_valid",[
    ("auto-labeled","true","mutator", False),
    ("app","test-app", "mutator",False),
    ("team","develop", "mutator",False),
    ("team-mutator","develop", "mutator",True),
    ("app-mutator","develop", "mutator",True),
    ("app-mutator","develop", "departement",False),
    ("app-departement","develop", "departement",True),

])
def test_labels_suffix(key,value,suffix,is_valid):
    pod_spec = {
        "namespace": "test-namespace",
        "object": {
            "metadata": {
                "annotations": {"app": "test-app"},
                "labels": {
                    key: value
                }
                
            }
        }
    }
    is_valid_label,k = check_suffix(pod_spec=pod_spec,suffix=suffix)
    assert  is_valid_label == is_valid
    _key = k if not is_valid_label else None
    assert k == _key

def create_admission_review(namespace="default", kind="Pod", 
                            existing_labels=None, annotations=None):
    """Helper pour créer une AdmissionReview de test."""
    return {
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "request": {
            "uid": "test-uid-123",
            "kind": {"kind": kind},
            "namespace": namespace,
            "object": {
                "metadata": {
                    "name": "test-pod",
                    "namespace": namespace,
                    "labels": existing_labels or {},
                    "annotations": annotations or {}
                },
                "spec": {
                    "containers": [{"name": "test", "image": "nginx"}]
                }
            }
        }
    }


@pytest.mark.parametrize("load_env", [".env.dev"], indirect=True)
def test_mutate_pod_success_without_labels(client,load_env):
    """Test de mutation réussie d'un pod."""
    # Sans labels
    admission_review = create_admission_review(
        namespace="test-ns",
        annotations={"app": "my-app"}
    )

    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is True
    assert data["response"]["uid"] == "test-uid-123"
    assert "patch" in data["response"]

    patch = json.loads(base64.b64decode(data["response"]["patch"]).decode())
    patch_paths = [p["path"] for p in patch]
    # assert "/metadata/labels/auto-labeled" in patch_paths
    # assert "/metadata/labels/team-dev" in patch_paths
    

def test_mutate_non_pod_resource(client):
    admission_review = create_admission_review(kind="Service")
    
    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is True
    assert "patch" not in data["response"]

def test_mutate_system_namespace(client):
    """Test avec un pod dans un namespace système."""
    admission_review = create_admission_review(namespace="kube-system")
    
    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is True
    assert "patch" not in data["response"]

@pytest.mark.parametrize("load_env", [".env.prefix"], indirect=True)
def test_mutate_with_prefix(client,load_env):
    """Test avec un pod labelé avec un prefix et suffix correct"""
    admission_review = create_admission_review(
        existing_labels={
            "mutator-labeled": "true",
            }
    )

    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    
    data = response.json()
    assert data["response"]["allowed"] is True
    assert "patch"  in data["response"]
    # patch = json.loads(base64.b64decode(data["response"]["patch"]).decode())
    # patch_paths = [p["path"] for p in patch]
    # assert "/metadata/labels/auto-labeled" in patch_paths
    # assert "/metadata/labels/team-dev" in patch_paths
    
    
# def test_mutate_already_labeled_pod(client):
#     """Test avec un pod déjà labelé."""
#     admission_review = create_admission_review(
#         existing_labels={"auto-labeled": "true"}
#     )
    
#     response = client.post("/mutate", json=admission_review)
#     assert response.status_code == 200
    
#     data = response.json()
#     assert data["response"]["allowed"] is True
#     assert "patch" not in data["response"]

#     def test_mutate_invalid_request(self):
#         """Test avec une requête invalide."""
#         invalid_request = {"invalid": "data"}
        
#         response = client.post("/mutate", json=invalid_request)
#         assert response.status_code == 200
        
#         data = response.json()
#         assert data["response"]["allowed"] is True
#         assert "status" in data["response"]
#         assert "error" in data["response"]["status"]["message"].lower()

#     def test_mutate_empty_request(self):
#         """Test avec une requête vide."""
#         response = client.post("/mutate", json={})
#         assert response.status_code == 200
        
#         data = response.json()
#         assert data["response"]["allowed"] is True

# @pytest.mark.asyncio
# class TestAsyncEndpoints:
#     """Tests pour les endpoints asynchrones."""

#     @pytest.fixture
#     async def async_client(self,app):
#         """Client de test asynchrone."""
#         async with AsyncClient(app=app, base_url="http://test") as client:
#             yield client

#     async def test_async_health(self, async_client):
#         """Test asynchrone du endpoint de santé."""
#         response = await async_client.get("/health")
#         assert response.status_code == 200
#         data = response.json()
#         assert data["status"] == "healthy"

#     async def test_async_mutate(self, async_client):
#         """Test asynchrone de l'endpoint de mutation."""
#         admission_review = {
#             "apiVersion": "admission.k8s.io/v1",
#             "kind": "AdmissionReview",
#             "request": {
#                 "uid": "async-test-uid",
#                 "kind": {"kind": "Pod"},
#                 "namespace": "default",
#                 "object": {
#                     "metadata": {
#                         "name": "async-test-pod",
#                         "namespace": "default",
#                         "labels": {},
#                         "annotations": {}
#                     }
#                 }
#             }
#         }
        
#         response = await async_client.post("/mutate", json=admission_review)
#         assert response.status_code == 200
        
#         data = response.json()
#         assert data["response"]["allowed"] is True
#         assert data["response"]["uid"] == "async-test-uid"
