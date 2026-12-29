import tomllib
from pathlib import Path

from .providers.openai_compatible import Client

DEFAULTS = {
    "openai": {"base_url": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"},
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_env": "GEMINI_API_KEY",
    },
    "ollama": {"base_url": "http://localhost:11434/v1", "key_env": ""},
}


def load(path):
    config = tomllib.loads(Path(path).read_text(encoding="utf-8-sig")) if path else {}
    if set(config) - {"models", "strategies", "prompts", "deck", "judge", "providers", "rules"}:
        raise ValueError("Unexpected TOML keys")
    return config


def client_for(spec, config):
    provider, _, name = spec.partition(":")
    if not _:
        provider, name = "openai", spec
    custom = config.get("providers", {})
    if not name or provider not in (DEFAULTS | custom):
        raise ValueError(f"Unknown provider or missing model: {spec}")
    params = custom[provider] if provider in custom else DEFAULTS[provider]
    if not {"base_url", "key_env"} <= params.keys() or set(params) - {
        "base_url",
        "key_env",
        "timeout",
        "json_mode",
    }:
        raise ValueError("Provider needs base_url and key_env, optional timeout and json_mode")
    client = Client(name, **params)
    return client


def cycle(values, n, offset):
    if (
        not isinstance(values, list)
        or not values
        or not all(isinstance(v, str) and v for v in values)
    ):
        raise ValueError("Expected a non-empty list of names")
    return [values[(i + offset) % len(values)] for i in range(n)]
