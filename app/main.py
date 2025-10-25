import json
import base64
from app.models import AdmissionReview, AdmissionResponse
from app.settings import get_settings
from typing import Dict, Any
from fastapi import FastAPI, Request
import logging
import re
# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Pod Label Mutating Webhook")

def create_patch(labels_to_add: Dict[str, str]) -> str:
    """Create JSON patych to add labels to a pod."""
    patches = []
    for key, value in labels_to_add.items():
        patch = {
            "op": "add",
            "path": f"/metadata/labels/{key.replace('/', '~1')}",
            "value": value
        }
        patches.append(patch)
    patch_json = json.dumps(patches)
    return base64.b64encode(patch_json.encode()).decode()

def should_mutate_pod(pod_spec: Dict[str, Any]) -> bool:
    """Checks if the pod should be mutated."""
    namespace = pod_spec.get("namespace", "")
    if namespace.startswith("kube-"):
        return False
    return True

def check_prefix(labels: Dict[str, Any],prefix)-> (bool,str):
    """Check label prefix"""
    for k in labels:
        if not k.startswith(prefix):
            return False, k
    return True, None

def check_suffix(labels: Dict[str, Any],suffix)-> (bool,str):
    """Check label suffix"""
    for k in labels:
        if not k.endswith(suffix):
            return False, k
    return True, None

def get_labels_to_add() -> Dict[str, str]:
    settings = get_settings()
    labels = settings.LABELS_TO_ADD.copy()    
    new_labels = {}
    for k in list(labels.keys()):
        current_label_value = k
        if settings.LABEL_PREFIX:
            if not current_label_value.startswith(settings.LABEL_PREFIX):
                current_label_value = f"{settings.LABEL_PREFIX}{current_label_value}"
        if settings.LABEL_SUFFIX:
            if not current_label_value.endswith(settings.LABEL_SUFFIX):
                current_label_value = f"{current_label_value}{settings.LABEL_SUFFIX}"
        new_labels[current_label_value] = labels[k]   
    return new_labels



def check_regex(labels: Dict[str, Any], regex: str) -> (bool, str):
    """Check label regex"""
    try:
        for k in labels:
            print(f"Checking label {k} {regex} with regex {regex.match(k)}")
            if not regex.match(k):
                return False, k
        return True, None
    except re.error as e:
        print(f"Invalid regex pattern: {regex}, error: {e}")
        return False, "invalid_regex_pattern"

def __get_prefix_suffix_check_response(type: str, uid: str, label: str, condition) -> Dict[str, Any]:
    return AdmissionReview(
                apiVersion="admission.k8s.io/v1",
                kind="AdmissionReview",
                response={"uid": uid,
                    "allowed": False,
                    "status": {
                        "message": f"Label '{label}' does not conform to required {type} '{condition}'"
                    }
                }
    )

    
@app.post("/mutate", response_model=AdmissionReview,tags=["mutation"])
async def mutate_pod(request: Request):
    """Endpoint principal pour la mutation des pods."""
    settings = get_settings()

    try:
        body = await request.json()
        logger.info(f"Received admission review: {json.dumps(body, indent=2)}")
        admission_review = AdmissionReview(**body)
        request_info = admission_review.request
        
        if request_info.get("kind", {}).get("kind") != "Pod":
            response = AdmissionResponse(
                uid=request_info["uid"],
                allowed=True
            )
        else:
            labels = request_info.get("object", {}).get("metadata", {}).get("labels", {})
            if settings.LABEL_PREFIX:
                is_valid_label,k = check_prefix(labels=labels,prefix=settings.LABEL_PREFIX)
                if not is_valid_label:
                    return __get_prefix_suffix_check_response(type="prefix", uid=request_info["uid"], label=k, condition=settings.LABEL_PREFIX)
                
            if settings.LABEL_SUFFIX:
                is_valid_label,k = check_suffix(labels=labels,suffix=settings.LABEL_SUFFIX)
                if not is_valid_label:
                    return __get_prefix_suffix_check_response(type="suffix", uid=request_info["uid"], label=k, condition=settings.LABEL_SUFFIX)
                    
            if settings.LABEL_REGEX:
                is_valid_label,k = check_regex(labels=labels,regex=settings.LABEL_REGEX)
                if not is_valid_label:
                    return __get_prefix_suffix_check_response(type="regex", uid=request_info["uid"], label=k, condition=settings.LABEL_REGEX)
                
            labels_to_add = get_labels_to_add()       
            if should_mutate_pod(request_info) and labels_to_add:
                patch = create_patch(labels_to_add)
                response = AdmissionResponse(
                    uid=request_info["uid"],
                    allowed=True,
                    patch=patch,
                    patchType="JSONPatch"
                )
            else:
                response = AdmissionResponse(
                    uid=request_info["uid"],
                    allowed=True
                )
        admission_response = {
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": response.model_dump(exclude_none=True)
        }
        
        logger.info(f"Sending response: {json.dumps(admission_response, indent=2)}")
        return admission_response
        
    except Exception as e:
        logger.error(f"Error processing admission review: {str(e)}")
        # En cas d'erreur, on permet la création du pod sans mutation
        return {
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": {
                "uid": body.get("request", {}).get("uid", ""),
                "allowed": True,
                "status": {
                    "message": f"Webhook error but allowing pod creation: {str(e)}"
                }
            }
        }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "message": "Pod label mutating webhook is running"}

@app.get("/")
async def root():
    settings = get_settings()

    """Root endpoint avec information sur le webhook."""
    return {
        "name": "Pod Label Mutating Webhook",
        "version": settings.WEBHOOK_VERSION,
        "description": "Validate label with prefix, suffix and regex for Kubernetes pods via mutating webhook",
        "endpoints": {
            "/mutate": "Main mutation endpoint",
            "/health": "Health check",
            "/docs": "API documentation"
        }
    }
