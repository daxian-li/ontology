"""应用配置 — 从 .env 和环境变量加载"""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # 项目根目录
    PROJECT_ROOT: Path = Path(__file__).parent.parent

    # 数据库
    DB_PATH: str = "data/oo.db"

    # ChromaDB
    CHROMA_PATH: str = "data/chroma"
    CHROMA_COLLECTION: str = "kb_tax"

    # YAML Schema
    SCHEMA_DIR: str = "data/schemas"

    # 企业数据目录
    ENTERPRISES_DIR: str = "data/enterprises"

    # LLM API Keys（从环境变量注入，真实 Key 存 macOS Keychain）
    KIMI_API_KEY: str = ""
    KIMI_BASE_URL: str = "https://api.moonshot.cn/v1"
    KIMI_MODEL: str = "moonshot-v1-8k"

    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    QWEN_API_KEY: str = ""
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    QWEN_MODEL: str = "qwen-plus"

    # LLM 调用配置
    LLM_TIMEOUT: int = 60
    LLM_MAX_RETRIES: int = 1
    LLM_TEMPERATURE: float = 0.1

    # JWT
    JWT_SECRET_KEY: str = "dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    # CORS
    CORS_ORIGINS: str = "http://localhost:3070"

    # 安全
    BCRYPT_ROUNDS: int = 12

    def db_url(self) -> str:
        abs_path = (self.PROJECT_ROOT / self.DB_PATH).resolve()
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{abs_path}"

    def chroma_persist_dir(self) -> str:
        abs_path = (self.PROJECT_ROOT / self.CHROMA_PATH).resolve()
        return str(abs_path)

    def schema_dir_abs(self) -> str:
        return str((self.PROJECT_ROOT / self.SCHEMA_DIR).resolve())


settings = Settings()
