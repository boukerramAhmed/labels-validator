import json
import base64
import logging

logger = logging.getLogger(__name__)

def create_patch(operations):
    """Crée un patch JSON à partir d'une liste d'opérations"""
    return operations

def encode_patch(patch_operations):
    """Encode un patch en base64 pour Kubernetes"""
    if not patch_operations:
        return None
    
    patch_json = json.dumps(patch_operations)
    patch_bytes = patch_json.encode('utf-8')
    patch_b64 = base64.b64encode(patch_bytes).decode('utf-8')
    
    logger.debug(f"Encoded patch: {patch_b64}")
    return patch_b64

def decode_patch(encoded_patch):
    """Décode un patch base64 (utile pour le debug)"""
    if not encoded_patch:
        return None
    
    patch_bytes = base64.b64decode(encoded_patch.encode('utf-8'))
    patch_json = patch_bytes.decode('utf-8')
    return json.loads(patch_json)