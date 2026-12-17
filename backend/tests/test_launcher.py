"""Regression checks for the shared local launcher."""

import socket
import sys
import threading
from types import SimpleNamespace

import httpx
import pytest

import main


def test_browser_opens_only_after_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "http://127.0.0.1:8010"
    requests: list[str] = []
    opened: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if len(requests) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"status": "ready"})

    def open_browser(address: str, new: int) -> bool:
        assert requests == [url + "/ready", url + "/ready"]
        opened.append(address)
        return True

    client = httpx.Client(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(main.httpx, "Client", lambda **kwargs: client)
    monkeypatch.setattr(main.webbrowser, "open", open_browser)
    server = SimpleNamespace(started=True, should_exit=False)
    ready = threading.Event()
    main.open_when_ready(server, url, threading.Event(), ready)
    assert ready.is_set()
    assert opened == [url]


def test_startup_timeout_never_opens_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "STARTUP_TIMEOUT", 0)
    opened: list[str] = []
    monkeypatch.setattr(main.webbrowser, "open", lambda url, new: opened.append(url))
    server = SimpleNamespace(started=False, should_exit=False)
    ready = threading.Event()
    main.open_when_ready(server, "http://127.0.0.1:8010", threading.Event(), ready)
    assert server.should_exit
    assert not ready.is_set()
    assert not opened


def test_occupied_port_does_not_start_server(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        if sys.platform == "win32":
            occupied.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        port = occupied.getsockname()[1]
        monkeypatch.setattr(sys, "argv", ["main.py", "--port", str(port)])
        assert main.main() == 1
        assert "занят или недоступен" in capsys.readouterr().out
