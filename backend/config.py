from pydantic_settings import BaseSettings
from pydantic import ConfigDict, model_validator
from typing import Optional
import urllib.parse

# cloudflared tunnel --url http://127.0.0.1:8000


class Settings(BaseSettings):
    # ============= DATABASE =============
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_root_password: str = ""
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "ecommerce_db"
    database_url: str = ""

    @model_validator(mode="after")
    def build_database_url(self) -> "Settings":
        if not self.database_url:
            pw = urllib.parse.quote_plus(self.mysql_password)
            self.database_url = (
                f"mysql+aiomysql://{self.mysql_user}:{pw}"
                f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            )
        return self

    secret_key: str = "your-super-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # ============= FIREBASE =============
    firebase_credentials_path: Optional[str] = None
    firebase_server_key: Optional[str] = None

    # ============= SOCIAL AUTH =============
    google_client_id: Optional[str] = None
    facebook_app_id: Optional[str] = None
    facebook_app_secret: Optional[str] = None

    # ============= PAIEMENT HAÏTI =============

    # MonCash
    moncash_client_id: Optional[str] = None
    moncash_secret_key: Optional[str] = None
    moncash_sandbox: bool = True
    moncash_return_url: Optional[str] = None
    moncash_alert_url: Optional[str] = None

    # NatCash
    natcash_api_key: Optional[str] = None
    natcash_sandbox: bool = True

    # ============= EMAIL / SMTP =============
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@infinity-cycle.com"

    # ============= SERVICES EXTERNES =============
    google_maps_api_key: Optional[str] = None
    sms_api_key: Optional[str] = None
    base_url: Optional[str] = None
    frontend_url: str = "https://omnicarthaiti.com"

    # ============= FILE UPLOADS =============
    upload_dir: str = "./storage"
    max_file_size: int = 5 * 1024 * 1024  # 5MB

    # ============= APPLICATION =============
    app_name: str = "Omni Cart"
    debug: bool = True

    # ============= CORS =============
    cors_origins: list = ["*"]
    cors_allow_origin_regex: Optional[str] = None

    # ============= CONFIG =============
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra='allow'
    )


settings = Settings()
