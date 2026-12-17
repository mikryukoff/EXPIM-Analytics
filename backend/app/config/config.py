from dataclasses import dataclass
from functools import lru_cache

from environs import Env


@dataclass(frozen=True, slots=True)
class App:
    """Метаданные приложения из окружения."""

    project_name: str
    version: str
    environment: str


@dataclass(frozen=True, slots=True)
class Logger:
    """Каталог audit-логов и флаги HTTP-детализации."""

    logs_path: str
    log_body_enabled: bool
    log_verbose_http: bool


@dataclass(frozen=True, slots=True)
class UserData:
    """Корень рабочих данных (логи пользователей, загрузки)."""

    base_path: str
    uploads_path: str


@dataclass(frozen=True, slots=True)
class Config:
    app: App
    logger: Logger
    user_data: UserData


@lru_cache(maxsize=1)
def get_config() -> Config:
    env = Env()
    mode = env.str("ENVIRONMENT", "production")
    if mode not in {
        "development",
        "test",
        "production",
        "staging",
        "prod",
        "local",
        "dev",
    }:
        raise ValueError("Unknown environment")
    prod = mode in {"production", "prod", "staging"}
    logs = Logger(
        env.str("LOGS_OUTPUT_PATH", "data/logs"),
        env.bool("LOG_BODY_ENABLED", False),
        env.bool("LOG_VERBOSE_HTTP", False),
    )
    if prod and (logs.log_body_enabled or logs.log_verbose_http):
        raise ValueError("Disable debug logs")

    return Config(
        App(
            env.str("PROJECT_NAME", "EXPIM Analytics"),
            env.str("VERSION", "0.1.0"),
            mode,
        ),
        logs,
        UserData(
            env.str("DATA_BASE_PATH", "data"), env.str("UPLOADS_PATH", "data/uploads")
        ),
    )
