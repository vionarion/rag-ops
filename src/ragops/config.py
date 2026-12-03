import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    pg_host: str = os.getenv("POSTGRES_HOST", "127.0.0.1")
    pg_port: int = int(os.getenv("POSTGRES_PORT", "5560"))
    pg_db: str = os.getenv("POSTGRES_DB", "ragops")
    pg_user: str = os.getenv("POSTGRES_USER", "ragops")
    pg_password: str = os.getenv("POSTGRES_PASSWORD", "")

    llm_api_base: str = os.getenv("LLM_API_BASE", "http://127.0.0.1:4000")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "deepseek")

    embed_model: str = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
    api_port: int = int(os.getenv("RAGOPS_API_PORT", "8070"))

    @property
    def dsn(self) -> str:
        return (
            f"host={self.pg_host} port={self.pg_port} dbname={self.pg_db} "
            f"user={self.pg_user} password={self.pg_password}"
        )


settings = Settings()
