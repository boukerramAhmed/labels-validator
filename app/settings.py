from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator
from typing import Dict,Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Configuration de l'application webhook."""

    WEBHOOK_VERSION: str = "1.0.0"
    TEAM_DEV: str = "forge"
    LABELS_TO_ADD: Dict[str, str] = Field(default_factory=dict)
    LABEL_PREFIX: Optional[str] = None
    LABEL_SUFFIX: Optional[str] = None
    
    # @model_validator(mode='after')
    # def set_default_labels(self):
    #     """Définit les labels par défaut."""
    #     if not self.LABELS_TO_ADD:
    #         self.LABELS_TO_ADD = {
    #             "auto-labeled": "true",

    #         }
    #         self.LABELS_TO_ADD.update(
    #                         {
    #                             "webhook-version": self.WEBHOOK_VERSION,
    #                             "team-dev": self.TEAM_DEV
    #                         })
    #     return self
    
    model_config = SettingsConfigDict(
        extra="ignore",
        case_sensitive=True,
        env_file=None
    )

    
@lru_cache()
def get_settings() -> Settings:
    """Renvoie une instance des settings."""
    return Settings()

