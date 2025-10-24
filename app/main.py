import json
import base64
from app.models import AdmissionReview, AdmissionResponse
from app.settings import get_settings
from typing import Dict, Any, Optional
from fastapi import FastAPI, Request
from pydantic import BaseModel
import logging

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
    # do not mutate pods in kube-system or kube-public namespaces
    namespace = pod_spec.get("namespace", "")
    if namespace.startswith("kube-"):
        print("Pod in system namespace, not mutating")
        return False
    
    # Check if the pod already has the auto-labeled label
    existing_labels = pod_spec.get("object", {}).get("metadata", {}).get("labels", {})
    if "auto-labeled" in existing_labels:
        return False
    return True

def check_prefix(labels: Dict[str, Any],prefix)-> (bool,str):
    """Check label prefix"""
    for k in labels:
        if not k.startswith(prefix):
            return False, k
    return True, None

def check_suffix(pod_spec: Dict[str, Any],suffix)-> (bool,str):
    """Check label suffix"""
    for k in pod_spec.get("object", {}).get("metadata", {}).get("labels", {}):
        if not k.endswith(suffix):
            return False, k
    return True, None

def get_labels_to_add(pod_spec: Dict[str, Any]) -> Dict[str, str]:
    settings = get_settings()

    """Détermine quels labels ajouter au pod."""
    labels = settings.LABELS_TO_ADD.copy()    
    labels["auto-labeled"] = "true"
    
    return labels

@app.post("/mutate")
async def mutate_pod(request: Request):
    """Endpoint principal pour la mutation des pods."""
    settings = get_settings()

    try:
        body = await request.json()
        # logger.info(f"Received admission review: {json.dumps(body, indent=2)}")
        admission_review = AdmissionReview(**body)
        request_info = admission_review.request
        
        if request_info.get("kind", {}).get("kind") != "Pod":
            # logger.info("Not a Pod resource, allowing without mutation")
            response = AdmissionResponse(
                uid=request_info["uid"],
                allowed=True
            )
        else:
            if settings.LABEL_PREFIX:
                
                print("labels to add", settings.LABELS_TO_ADD)
                labels = {}
                for k, v in settings.LABELS_TO_ADD.items():
                    print(f"Label to add: {k}={v}")
                    labels[f"{settings.LABEL_PREFIX}{k}"] = v
                print("Labels after prefixing:", labels)
                labels = request_info.get("object", {}).get("metadata", {}).get("labels", {})
                is_valid_label,k = check_prefix(labels=labels,prefix=settings.LABEL_PREFIX)
                
                if not is_valid_label:
                    logger.info(f"Pod has invalid label prefix on key: {k}, allowing without mutation")
                    return {
                        "apiVersion": "admission.k8s.io/v1",
                        "kind": "AdmissionReview",
                        "response": {
                            "uid":request_info["uid"],
                            "allowed": False,
                            "status": {
                                "message": f"Label '{k}' does not conform to required prefix '{settings.LABEL_PREFIX}'"
                            }
                        }
                    }
                    
            if settings.LABEL_SUFFIX:
                is_valid_label,k = check_suffix(pod_spec=request_info,suffix=settings.LABEL_SUFFIX)
                if not is_valid_label:
                    logger.info(f"Pod has invalid label suffix on key: {k}, allowing without mutation")
                    return {
                        "apiVersion": "admission.k8s.io/v1",
                        "kind": "AdmissionReview",
                        "response": {
                            "uid":request_info["uid"],
                            "allowed": False,
                            "status": {
                                "message": f"Label '{k}' does not conform to required suffix '{settings.LABEL_SUFFIX}'"
                            }
                        }
                    }        
            if should_mutate_pod(request_info):
                labels_to_add = get_labels_to_add(request_info)
                patch = create_patch(labels_to_add)
                # logger.info(f"Mutating pod with labels: {labels_to_add}")
                response = AdmissionResponse(
                    uid=request_info["uid"],
                    allowed=True,
                    patch=patch,
                    patchType="JSONPatch"
                )
            else:
                # logger.info("Pod should not be mutated")
                response = AdmissionResponse(
                    uid=request_info["uid"],
                    allowed=True
                )
        
        # Créer la réponse finale
        admission_response = {
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "response": response.dict(exclude_none=True)
        }
        
        # logger.info(f"Sending response: {json.dumps(admission_response, indent=2)}")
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
        "description": "Automatically adds labels to pods",
        "endpoints": {
            "/mutate": "Main mutation endpoint",
            "/health": "Health check",
            "/docs": "API documentation"
        }
    }
