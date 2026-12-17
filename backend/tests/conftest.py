"""Все файлы интеграционных тестов изолированы от рабочей БД и логов."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

from environs import Env

_test_data = TemporaryDirectory(prefix="expim-tests-")
Env.read_env = lambda *args, **kwargs: None
os.environ.update(
    ENVIRONMENT="test",
    DATA_BASE_PATH=_test_data.name,
    LOGS_OUTPUT_PATH=str(Path(_test_data.name) / "logs"),
    LOG_BODY_ENABLED="false",
    LOG_VERBOSE_HTTP="false",
)
