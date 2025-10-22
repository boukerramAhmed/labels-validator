from typing import Dict, Any, Optional
from pydantic import BaseModel

class AdmissionReview(BaseModel):
    apiVersion: str
    kind: str
    request: Dict[str, Any]

class AdmissionResponse(BaseModel):
    uid: str
    allowed: bool
    status: Optional[Dict[str, Any]] = None
    patch: Optional[str] = None
    patchType: Optional[str] = None
    
    
