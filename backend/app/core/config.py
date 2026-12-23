from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


# notification-hub/
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    sqlserver_sa_password: SecretStr

    sqlserver_host: str = "127.0.0.1"
    sqlserver_port: int = 1433
    sqlserver_database: str = "NotificationHub"
    sqlserver_user: str = "sa"

    odbc_driver: str = "ODBC Driver 18 for SQL Server"
    # Kafka configuration
    kafka_bootstrap_servers: str = "127.0.0.1:9092"
    kafka_notifications_topic: str = "notifications.dispatch"

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mssql+pyodbc",
            username=self.sqlserver_user,
            password=self.sqlserver_sa_password.get_secret_value(),
            host=self.sqlserver_host,
            port=self.sqlserver_port,
            database=self.sqlserver_database,
            query={
                "driver": self.odbc_driver,
                "Encrypt": "yes",
                "TrustServerCertificate": "yes"
            }
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()