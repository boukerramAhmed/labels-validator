from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator
from typing import Dict,Optional


class Settings(BaseSettings):
    """Configuration de l'application webhook."""
    
    # Plus besoin de Field(env="...") en Pydantic V2
    # Le nom de la variable correspond automatiquement à la variable d'environnement
    WEBHOOK_VERSION: str = "1.0.0"
    TEAM_DEV: str = "forge"
    LABELS_TO_ADD: Dict[str, str] = Field(default_factory=dict)
    LABEL_PREFIX: Optional[str] = None
    
    @model_validator(mode='after')
    def set_default_labels(self):
        """Définit les labels par défaut."""
        if not self.LABELS_TO_ADD:
            self.LABELS_TO_ADD = {
                "auto-labeled": "true",
                "webhook-version": self.WEBHOOK_VERSION,
                "team-dev": self.TEAM_DEV
            }
        return self
    
    # Nouvelle syntaxe Pydantic V2 pour la configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True
    )

def get_settings(env_file: Optional[str] = None) -> Settings:
    """Factory function pour créer les settings avec un fichier .env spécifique."""
    if env_file:
        return Settings(_env_file=env_file)
    return Settings()


settings = Settings()