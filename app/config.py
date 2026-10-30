from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from psycopg.conninfo import make_conninfo

class Settings(BaseSettings):
    POSTGRES_HOST: str = 'localhost'
    POSTGRES_PORT: int = Field(5432, ge=1, le=65535)
    POSTGRES_DB: str = 'olist_db'
    POSTGRES_USER: str = 'olist_app'
    POSTGRES_PASSWORD: SecretStr
    DB_POOL_MIN_SIZE: int = Field(2, ge=1)
    DB_POOL_MAX_SIZE: int = Field(10, ge=1)
    ANALYTICS_WORK_MEM_MB: int = Field(16, ge=4, le=32)
    APP_NAME: str = 'Olist Core Data API'
    DEBUG: bool = False
    JWT_SECRET: SecretStr | None = None
    JWT_ISSUER: str = 'olistcore'
    JWT_AUDIENCE: str = 'olistcore-api'
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    @model_validator(mode='after')
    def validate_settings(self):
        if self.DB_POOL_MIN_SIZE > self.DB_POOL_MAX_SIZE:
            raise ValueError('DB_POOL_MIN_SIZE exceeds DB_POOL_MAX_SIZE')
        if self.JWT_SECRET and len(self.JWT_SECRET.get_secret_value()) < 32:
            raise ValueError('JWT_SECRET must contain at least 32 characters')
        return self

    @property
    def database_url(self) -> str:
        return make_conninfo(host=self.POSTGRES_HOST, port=self.POSTGRES_PORT,
            dbname=self.POSTGRES_DB, user=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(), connect_timeout=5)

settings = Settings()
