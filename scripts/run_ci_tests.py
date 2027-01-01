"""Run backend tests only against the isolated GitHub Actions database."""

import os
from pathlib import Path
import socket
import sys

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise SystemExit("This runner is for GitHub Actions only.")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# The CI runner supplies no external integration credentials. In addition,
# block non-local Python socket connections during regression testing.
_original_connect = socket.socket.connect
_original_connect_ex = socket.socket.connect_ex


def _validate_address(address):
    if isinstance(address, tuple) and address[0] not in (
        "127.0.0.1", "::1", "localhost"
    ):
        raise RuntimeError("External network blocked during CI tests")


def _connect(sock, address):
    _validate_address(address)
    return _original_connect(sock, address)


def _connect_ex(sock, address):
    _validate_address(address)
    return _original_connect_ex(sock, address)


socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex

from app.infrastructure.database.engine import engine
import pytest

if engine.url.database != "servicenow_ci" or engine.url.host != "127.0.0.1":
    raise SystemExit("Refusing to test: unexpected database target.")

print("Testing isolated CI database:", engine.url.database)
raise SystemExit(pytest.main(["-q"]))
