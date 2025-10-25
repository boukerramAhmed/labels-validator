from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Dict,Optional
from functools import lru_cache
import re


def validate_label_prefix_pattern(pattern: str):
    """Valide un pattern de préfixe de label."""
    if not pattern:
        return True
    try:
        return re.compile(pattern)
    except re.error:
        return False
    
    
class Settings(BaseSettings):
    """Configuration de l'application webhook."""

    WEBHOOK_VERSION: str = "1.0.0"
    TEAM_DEV: str = "forge"
    LABELS_TO_ADD: Dict[str, str] = Field(default_factory=dict)
    LABEL_PREFIX: Optional[str] = None
    LABEL_SUFFIX: Optional[str] = None
    LABEL_REGEX: Optional[str] = None
    
    model_config = SettingsConfigDict(
        extra="ignore",
        case_sensitive=True,
        env_file=None
    )

    @field_validator('LABEL_REGEX')
    @classmethod
    def validate_regex_pattern(cls, v: str):
        if not v:  
            return v
        
        if compiled_regex := validate_label_prefix_pattern(v):
            return compiled_regex
        raise ValueError(f"Invalid regex: '{v}'")
    
@lru_cache()
def get_settings() -> Settings:
    """Renvoie une instance des settings."""
    return Settings()

