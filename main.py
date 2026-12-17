"""Local launcher shared by start.bat and start.sh."""

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

import httpx
import uvicorn

HOST = "127.0.0.1"
DEFAULT_PORT = 8010
STARTUP_TIMEOUT = 60


def say(message: str) -> None:
    """Write instructions to the user's console."""
    sys.stdout.write(message + "\n")
    sys.stdout.flush()


def open_when_ready(
    server: uvicorn.Server,
    url: str,
    stopped: threading.Event,
    ready: threading.Event,
) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT
    with httpx.Client(timeout=1, trust_env=False) as client:
        while not stopped.is_set() and time.monotonic() < deadline:
            if server.started and not server.should_exit:
                try:
                    response = client.get(url + "/ready")
                    if (
                        response.status_code == 200
                        and response.json() == {"status": "ready"}
                        and not stopped.is_set()
                    ):
                        ready.set()
                        say(f"EXPIM Analytics готов: {url}")
                        say("Для остановки вернитесь в это окно и нажмите Ctrl+C.")
                        try:
                            opened = webbrowser.open(url, new=2)
                        except (OSError, webbrowser.Error):
                            opened = False
                        if not opened:
                            say(f"Откройте адрес в браузере вручную: {url}")
                        return
                except (httpx.HTTPError, ValueError):
                    pass
            stopped.wait(0.25)

    if not stopped.is_set():
        say("Не удалось дождаться готовности приложения. Проверьте сообщения выше.")
        server.should_exit = True


def main() -> int:
    parser = argparse.ArgumentParser(description="Запуск EXPIM Analytics")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    port = parser.parse_args().port
    if not 1024 <= port <= 65535:
        parser.error("Укажите порт от 1024 до 65535.")

    os.chdir(Path(__file__).resolve().parent)
    url = f"http://{HOST}:{port}"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        # Reserve the loopback port before startup and avoid sharing it.
        try:
            if sys.platform == "win32":
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind((HOST, port))
        except OSError as exc:
            say(f"Не удалось открыть порт {port}: он занят или недоступен.")
            say("Остановите другой сервер или укажите свободный порт через --port.")
            say(str(exc))
            return 1

        server = uvicorn.Server(
            uvicorn.Config("backend.app.main:app", host=HOST, port=port, workers=1)
        )
        stopped = threading.Event()
        ready = threading.Event()
        watcher = threading.Thread(
            target=open_when_ready, args=(server, url, stopped, ready), daemon=True
        )
        say(f"Запускаем EXPIM Analytics: {url}")
        watcher.start()
        try:
            server.run(sockets=[listener])
        except KeyboardInterrupt:
            say("Приложение остановлено.")
            return 0
        finally:
            stopped.set()

    if not ready.is_set():
        say("Приложение не запустилось. Проверьте сообщения выше.")
        return 1
    say("Приложение остановлено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
