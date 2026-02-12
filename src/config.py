"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable loading."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        protected_namespaces=("settings_",),  # Allow model_ prefix for ML settings
    )

    # Application
    app_name: str = "ScentAllergy"
    app_env: str = "development"
    debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Database (SQLite for development, PostgreSQL for production)
    database_url: str = "sqlite:///./data/scentallergy.db"
    database_echo: bool = False

    # Authentication
    secret_key: str = "change-this-secret-key-in-production"
    access_token_expire_minutes: int = 1440  # 24 hours
    algorithm: str = "HS256"

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # External APIs
    pubchem_api_url: str = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

    # Scraping
    scrape_delay_min: int = 2
    scrape_delay_max: int = 5
    user_agent: str = "ScentAllergyBot/1.0 (research project)"

    # ML Models
    model_path: str = "data/models"
    model_version: str = "v1.0.0"

    # ML Training
    ml_random_seed: int = 42
    ml_test_size: float = 0.15
    ml_val_size: float = 0.15
    ml_note_vocab_size: int = 500
    ml_note_position_vocab_size: int = 100

    # Random Forest (tuned)
    ml_rf_n_estimators: int = 100
    ml_rf_max_depth: int = 15
    ml_rf_min_samples_split: int = 5
    ml_rf_min_samples_leaf: int = 3

    # XGBoost (tuned)
    ml_xgb_n_estimators: int = 200
    ml_xgb_max_depth: int = 5
    ml_xgb_learning_rate: float = 0.05
    ml_xgb_early_stopping: int = 20
    ml_xgb_subsample: float = 0.8

    # Neural Network (tuned)
    ml_nn_epochs: int = 100
    ml_nn_batch_size: int = 32
    ml_nn_learning_rate: float = 0.001
    ml_nn_dropout: float = 0.4
    ml_nn_patience: int = 15
    ml_nn_hidden_sizes: str = "256,128"  # Comma-separated layer sizes

    # Ensemble Weights
    ml_ensemble_rf_weight: float = 0.25
    ml_ensemble_xgb_weight: float = 0.25
    ml_ensemble_nn_weight: float = 0.30
    ml_ensemble_rule_weight: float = 0.20

    # Logging
    log_level: str = "INFO"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
