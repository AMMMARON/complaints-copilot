"""Load settings.yaml + .env once. Paths are resolved relative to the project root."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"

load_dotenv(ROOT / ".env")


def _read_yaml(name: str) -> Any:
    with open(CONFIG_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def settings() -> dict:
    s = _read_yaml("settings.yaml")
    llm = s["llm"]
    llm["base_url"] = os.getenv("LLM_BASE_URL") or llm["base_url"]
    llm["model"] = os.getenv("LLM_MODEL", llm.get("model") or "") or ""
    return s


@lru_cache(maxsize=1)
def taxonomy() -> dict:
    return _read_yaml("taxonomy.yaml")["categories"]


def path(key: str) -> Path:
    return ROOT / settings()["paths"][key]


def valid_pairs() -> set[tuple[str, str]]:
    return {(c, sc) for c, cv in taxonomy().items() for sc in cv["subcategories"]}
