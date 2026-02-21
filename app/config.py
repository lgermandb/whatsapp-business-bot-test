"""Application configuration using Pydantic settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable loading."""
    
    # WhatsApp Cloud API
    verify_token: str = "default_verify_token_change_me"
    whatsapp_token: str = ""
    phone_number_id: str = ""
    business_account_id: str = ""
    
    # Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    
    # Application
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./data/whatsapp_bot.db"
    webhook_url: str = ""
    
    # AI
    gemini_api_key: str = ""
    groq_api_key: str = ""
    
    # Speech-to-Text
    deepgram_api_key: str = ""
    
    # Optional
    openai_api_key: str = ""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment.lower() == "production"
    
    @property
    def whatsapp_api_url(self) -> str:
        """Get WhatsApp API base URL."""
        return f"https://graph.facebook.com/v18.0/{self.phone_number_id}"


# Global settings instance
settings = Settings()
