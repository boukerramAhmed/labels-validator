import pytest
import json
import base64
from fastapi.testclient import TestClient
from app.main import app, create_patch, should_mutate_pod, get_labels_to_add, check_prefix,check_suffix
import pytest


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
    is_valid_label,k = check_suffix(labels=pod_spec.get("object", {}).get("metadata", {}).get("labels", {}),suffix=suffix)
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
@pytest.mark.parametrize("label_key,is_valid",[
    ("mutator-labeled",True),
    ("mutators-labeled",False),
    ("labeled",False),
])
def test_validate_labels_with_prefix(client,load_env,label_key,is_valid):
    """Test with prefix enforcement. prefix=mutator-"""
    admission_review = create_admission_review(
        existing_labels={
            label_key: "true",
            }
    )

    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is is_valid
 
 
 
@pytest.mark.parametrize("load_env", [".env.suffix"], indirect=True)
@pytest.mark.parametrize("label_key,is_valid",[
    ("label-suffixedmutated",True),
    ("label-suffixedmutatedzzzz",False),
    ("mutators-labeled",False),
    ("labeled",False),
])
def test_validate_labels_with_suffix(client,load_env,label_key,is_valid):
    """Test with prefix enforcement. prefix=mutator-"""
    admission_review = create_admission_review(
        existing_labels={
            label_key: "true",
            }
    )
    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    print(data)
    assert data["response"]["allowed"] is is_valid 


@pytest.mark.parametrize("load_env", [".env.regex"], indirect=True)
@pytest.mark.parametrize("label_key,is_valid",[
    ("mutators_1995-suffixedmutated",True),
    ("label-suffixedmutatedzzzz",False),
    ("mutators-labeled",False),
    ("labeled",False),
])
def test_validate_labels_with_regex(client,load_env,label_key,is_valid):
    """Test with regex enforcement. '^mutators_[1-9]{4}-.*$'"""
    admission_review = create_admission_review(
        existing_labels={
            label_key: "true",
            }
    )
    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is is_valid 
    
@pytest.mark.parametrize("load_env", [".env.no_labels"], indirect=True)
@pytest.mark.parametrize("label_processed",[
    ("prefix-team-suffix"),
])
def test_mutate_no_labels_to_add(client,load_env,label_processed):
    """Test with    prefix and suffix enforcement. labels_to_add='{"team": "dev"}' prefix=prefix, suffix=suffix"""
    admission_review = create_admission_review(
        existing_labels={
            }
    )
    response = client.post("/mutate", json=admission_review)
    assert response.status_code == 200
    data = response.json()
    assert data["response"]["allowed"] is True 
    
    