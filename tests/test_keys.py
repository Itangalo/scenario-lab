"""Tests for API keys entered on the workshop desk (scenario_lab/keys.py)."""

import io
import json
import os
import stat
import threading
import urllib.error
import urllib.request

import pytest

from scenario_lab import keys
from scenario_lab.facilitator import create_server
from scenario_lab.live import LiveError

KEY = "sk-or-v1-abcdefghijklmnop1234"


@pytest.fixture(autouse=True)
def clean_env(tmp_path, monkeypatch):
    for info in keys.PROVIDERS.values():
        monkeypatch.delenv(info["env"], raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("SCENARIO_LAB_KEYS_FILE", str(tmp_path / "cfg" / "keys.json"))
    monkeypatch.setattr(keys, "_SOURCES", {})
    yield
    for info in keys.PROVIDERS.values():
        os.environ.pop(info["env"], None)


def _status(provider):
    return next(k for k in keys.key_status() if k["provider"] == provider)


def test_session_key_is_used_but_not_saved():
    keys.set_key("openrouter", KEY)
    assert os.environ["OPENROUTER_API_KEY"] == KEY
    assert not keys.keys_file().exists()
    st = _status("openrouter")
    assert st["set"] and st["source"] == "session" and not st["remembered"]
    assert KEY not in json.dumps(keys.key_status())
    assert st["masked"] == "sk-or-…1234"


def test_remembered_key_is_saved_owner_only_and_loaded_at_start(monkeypatch):
    keys.set_key("openrouter", KEY, remember=True)
    path = keys.keys_file()
    assert json.loads(path.read_text()) == {"openrouter": KEY}
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    monkeypatch.delenv("OPENROUTER_API_KEY")
    monkeypatch.setattr(keys, "_SOURCES", {})
    keys.load_saved_keys()
    assert os.environ["OPENROUTER_API_KEY"] == KEY
    assert _status("openrouter")["source"] == "saved"


def test_environment_key_wins_over_a_saved_one(monkeypatch):
    keys.set_key("openrouter", KEY, remember=True)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-from-the-shell-0000")
    monkeypatch.setattr(keys, "_SOURCES", {})
    keys.load_saved_keys()
    assert os.environ["OPENROUTER_API_KEY"] == "sk-from-the-shell-0000"
    assert _status("openrouter")["source"] == "environment"


def test_saving_without_remember_forgets_a_saved_key():
    keys.set_key("openrouter", KEY, remember=True)
    keys.set_key("openrouter", KEY)
    assert not keys.keys_file().exists()


def test_remove_key_clears_environment_and_file():
    keys.set_key("anthropic", "sk-ant-abcdefghijklmnop", remember=True)
    keys.remove_key("anthropic")
    assert "ANTHROPIC_API_KEY" not in os.environ
    assert not keys.keys_file().exists()
    assert not _status("anthropic")["set"]


@pytest.mark.parametrize("bad", ["", "short", "has a space in it 123", "x" * 401])
def test_bad_keys_are_refused(bad):
    with pytest.raises(LiveError):
        keys.set_key("openrouter", bad)


def test_unknown_provider_is_refused():
    with pytest.raises(LiveError):
        keys.set_key("nope", KEY)


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_check_openrouter_key_reports_usage_and_limit(monkeypatch):
    keys.set_key("openrouter", KEY)
    seen = {}

    def fake(request, timeout=0):
        seen["auth"] = request.headers.get("Authorization")
        return _Response(json.dumps({"data": {"usage": 1.234, "limit": 20}}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = keys.check_key("openrouter")
    assert result["ok"] and "$1.23 of a $20.00 limit" in result["detail"]
    assert seen["auth"] == f"Bearer {KEY}"


def test_check_key_reports_a_refused_key_without_echoing_it(monkeypatch):
    keys.set_key("openrouter", KEY)

    def fake(request, timeout=0):
        raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", fake)
    result = keys.check_key("openrouter")
    assert not result["ok"] and "refused" in result["detail"] and KEY not in result["detail"]


def test_missing_key_warning_reads_routes():
    routes = ["openrouter:meta/x -> anthropic:claude", "us: openrouter:qwen/y"]
    assert "OpenRouter, Anthropic" in keys.missing_key_warning(routes)
    keys.set_key("openrouter", KEY)
    os.environ["ANTHROPIC_AUTH_TOKEN"] = "gateway-token-123"
    try:
        assert keys.missing_key_warning(routes) is None
    finally:
        del os.environ["ANTHROPIC_AUTH_TOKEN"]


def _req(port, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def _serve(tmp_path, host):
    server = create_server(port=0, host=host, scenarios_dir=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def test_http_keys_on_a_local_server(tmp_path):
    server, thread = _serve(tmp_path, "127.0.0.1")
    try:
        port = server.server_address[1]
        status, body = _req(port, "/api/keys", {"provider": "openrouter", "key": KEY})
        assert status == 200 and KEY not in json.dumps(body)
        status, body = _req(port, "/api/keys")
        assert body["local"] is True and KEY not in json.dumps(body)
        assert next(k for k in body["keys"] if k["provider"] == "openrouter")["set"]
        status, body = _req(port, "/api/keys/remove", {"provider": "openrouter"})
        assert status == 200 and "OPENROUTER_API_KEY" not in os.environ
    finally:
        server.shutdown()
        thread.join()


def test_http_keys_refused_when_the_server_listens_on_the_network(tmp_path):
    server, thread = _serve(tmp_path, "0.0.0.0")
    try:
        port = server.server_address[1]
        status, body = _req(port, "/api/keys", {"provider": "openrouter", "key": KEY})
        assert status == 400 and "this computer alone" in body["error"]
        assert "OPENROUTER_API_KEY" not in os.environ
    finally:
        server.shutdown()
        thread.join()
