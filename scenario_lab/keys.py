"""API keys entered in the browser, for facilitators without a terminal.

The providers read their keys from environment variables
(``OPENROUTER_API_KEY`` and so on). A key entered on the workshop desk is put
into this server process's environment, so every later model call – and every
batch started from the page, which inherits the environment – uses it.

A key lives in memory only, unless the facilitator asks to remember it on this
computer: then it is saved to a file in the user's own config folder (never
in the Scenario Lab folder, which may be synced or committed), readable only
by the user. Keys never go into run folders, logs, job output or API
responses; the page only ever sees a masked form.
"""

from __future__ import annotations

import json
import os
import stat
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

from .live import LiveError

PROVIDERS: dict[str, dict[str, str]] = {
    "openrouter": {"env": "OPENROUTER_API_KEY", "name": "OpenRouter", "prefix": "openrouter:"},
    "anthropic": {"env": "ANTHROPIC_API_KEY", "name": "Anthropic", "prefix": "anthropic:"},
    "openai": {"env": "OPENAI_API_KEY", "name": "OpenAI-compatible", "prefix": "openai:"},
}

# Where each provider's key came from in this process: "environment" (set
# before the server started), "saved" (from the key file), "session"
# (entered on the page, memory only).
_SOURCES: dict[str, str] = {}


def keys_file() -> Path:
    """The file remembered keys are saved to (``SCENARIO_LAB_KEYS_FILE`` overrides)."""
    explicit = os.environ.get("SCENARIO_LAB_KEYS_FILE")
    if explicit:
        return Path(explicit)
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "scenario-lab" / "keys.json"


def _read_saved() -> dict[str, str]:
    try:
        data = json.loads(keys_file().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if k in PROVIDERS and isinstance(v, str) and v}


def _write_saved(saved: dict[str, str]) -> None:
    path = keys_file()
    if not saved:
        if path.exists():
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.parent.chmod(stat.S_IRWXU)
    except OSError:
        pass
    # Create with owner-only permissions before any key is written.
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(saved, handle, indent=2)
    path.chmod(0o600)


def load_saved_keys() -> None:
    """At server start: note keys already in the environment, add saved ones.

    A key set in the environment wins over a saved one, so a facilitator who
    starts the server with their own key in the shell is never overridden.
    """
    for provider, info in PROVIDERS.items():
        if os.environ.get(info["env"]):
            _SOURCES.setdefault(provider, "environment")
    for provider, key in _read_saved().items():
        env = PROVIDERS[provider]["env"]
        if not os.environ.get(env):
            os.environ[env] = key
            _SOURCES[provider] = "saved"


def mask(key: str) -> str:
    key = key.strip()
    if len(key) <= 12:
        return "…" + key[-2:]
    return key[:6] + "…" + key[-4:]


def key_status() -> list[dict[str, Any]]:
    """Which providers have a key, from where, masked. Never the key itself."""
    saved = _read_saved()
    out = []
    for provider, info in PROVIDERS.items():
        value = os.environ.get(info["env"]) or ""
        source = _SOURCES.get(provider) or ("environment" if value else "")
        out.append(
            {
                "provider": provider,
                "name": info["name"],
                "env": info["env"],
                "prefix": info["prefix"],
                "set": bool(value),
                "source": source if value else "",
                "masked": mask(value) if value else "",
                "remembered": provider in saved,
            }
        )
    return out


def _check_provider(provider: str) -> dict[str, str]:
    info = PROVIDERS.get(provider)
    if info is None:
        raise LiveError(f"Unknown provider: {provider}.")
    return info


def set_key(provider: str, key: str, remember: bool = False) -> list[dict[str, Any]]:
    """Use a key from now on; with ``remember``, also on later server starts."""
    info = _check_provider(provider)
    key = (key or "").strip()
    if len(key) < 10 or len(key) > 400 or any(c.isspace() for c in key):
        raise LiveError("That does not look like an API key (no spaces, at least 10 characters).")
    os.environ[info["env"]] = key
    _SOURCES[provider] = "saved" if remember else "session"
    saved = _read_saved()
    if remember:
        saved[provider] = key
    else:
        saved.pop(provider, None)
    _write_saved(saved)
    return key_status()


def remove_key(provider: str) -> list[dict[str, Any]]:
    """Stop using a provider's key in this server and forget a saved one.

    A key that came from the environment comes back when the server is
    started again from that environment; this only clears it here.
    """
    info = _check_provider(provider)
    os.environ.pop(info["env"], None)
    _SOURCES.pop(provider, None)
    saved = _read_saved()
    if saved.pop(provider, None) is not None:
        _write_saved(saved)
    return key_status()


def _get_json(url: str, headers: dict[str, str], timeout: float = 15.0) -> Any:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (fixed https URLs)
        return json.loads(response.read().decode("utf-8"))


def check_key(provider: str) -> dict[str, Any]:
    """Check the current key with one free request to the provider.

    OpenRouter's key endpoint also reports usage and any credit limit set on
    the key, which is the simplest spending cap a facilitator can have.
    """
    info = _check_provider(provider)
    key = os.environ.get(info["env"]) or ""
    if not key:
        raise LiveError(f"No {info['name']} key is set.")
    try:
        if provider == "openrouter":
            data = _get_json("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {key}"})
            d = data.get("data", {}) if isinstance(data, dict) else {}
            usage, limit = d.get("usage"), d.get("limit")
            detail = f"Used so far: ${float(usage or 0):.2f}"
            detail += f" of a ${float(limit):.2f} limit on this key." if limit is not None else "; no credit limit is set on this key."
            return {"provider": provider, "ok": True, "detail": detail, "usage_usd": usage, "limit_usd": limit}
        if provider == "anthropic":
            _get_json(
                "https://api.anthropic.com/v1/models?limit=1",
                {"x-api-key": key, "anthropic-version": "2023-06-01"},
            )
            return {"provider": provider, "ok": True, "detail": "The key works."}
        base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        _get_json(f"{base}/models", {"Authorization": f"Bearer {key}"})
        return {"provider": provider, "ok": True, "detail": f"The key works with {base}."}
    except urllib.error.HTTPError as e:
        reason = "the key was refused" if e.code in (401, 403) else f"the provider answered {e.code}"
        return {"provider": provider, "ok": False, "detail": f"Not working: {reason}."}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        return {"provider": provider, "ok": False, "detail": f"Could not reach the provider ({type(e).__name__})."}


def is_local_host(host: str) -> bool:
    """Whether the server only listens on this machine."""
    return host in ("127.0.0.1", "localhost", "::1") or host.startswith("127.")


def providers_used(scenario_models: list[str]) -> list[str]:
    """Providers named by a scenario's model routes, e.g. ``openrouter:…``."""
    found = []
    for model in scenario_models:
        for provider, info in PROVIDERS.items():
            # Routes can be fallback chains or per-actor maps, so look anywhere.
            if info["prefix"] in str(model) and provider not in found:
                found.append(provider)
    return found


def missing_key_warning(scenario_models: list[str]) -> Optional[str]:
    """A sentence for the page when a scenario needs a provider with no key."""
    def has_key(provider: str) -> bool:
        if os.environ.get(PROVIDERS[provider]["env"]):
            return True
        # An Anthropic-compatible gateway authenticates with a token instead.
        return provider == "anthropic" and bool(os.environ.get("ANTHROPIC_AUTH_TOKEN"))

    missing = [PROVIDERS[p]["name"] for p in providers_used(scenario_models) if not has_key(p)]
    if not missing:
        return None
    return f"No API key for {', '.join(missing)}: add one under Model access on the workshop desk."
