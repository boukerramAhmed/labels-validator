from typing import Dict, Any, Optional
from pydantic import BaseModel

class AdmissionReview(BaseModel):
    apiVersion: str
    kind: str
    request: Optional[Dict[str, Any]] = None
    response: Optional[Dict[str, Any]] = None
    

class AdmissionResponse(BaseModel):
    uid: str
    allowed: bool
    status: Optional[Dict[str, Any]] = None
    patch: Optional[str] = None
    patchType: Optional[str] = None
    
    



