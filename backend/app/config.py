from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./prescreen.db"

    bolna_api_key: str = ""
    bolna_agent_id: str = ""
    bolna_api_base: str = "https://api.bolna.ai"
    bolna_webhook_secret: str = "dev-secret-change-me"

    openai_api_key: str = ""

    default_company_name: str = "Acme Corp"
    default_followup_days: int = 5

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    host: str = "0.0.0.0"
    port: int = 8000

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
