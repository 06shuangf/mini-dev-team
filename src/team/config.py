"""Application configuration (mirrors project 1 conventions)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_GLM_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
DEFAULT_GLM_MODEL = "glm-4.6"
DEFAULT_MAX_ROUNDS = 3


@dataclass(frozen=True)
class Settings:
    glm_api_key: str
    glm_base_url: str
    glm_model: str
    max_rounds: int

    @property
    def is_dummy(self) -> bool:
        """True when running with a placeholder key (offline tests)."""
        return self.glm_api_key in ("", "dummy")


def load_settings(env_file: Path | None = None) -> Settings:
    load_dotenv(env_file or PROJECT_ROOT / ".env", override=False)

    api_key = (os.getenv("GLM_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError(
            "GLM_API_KEY is not set. Copy .env.example to .env and fill in "
            "your key from https://open.bigmodel.cn/."
        )

    try:
        max_rounds = int(os.getenv("MAX_ROUNDS") or DEFAULT_MAX_ROUNDS)
    except ValueError:
        max_rounds = DEFAULT_MAX_ROUNDS

    return Settings(
        glm_api_key=api_key,
        glm_base_url=(os.getenv("GLM_BASE_URL") or DEFAULT_GLM_BASE_URL).strip(),
        glm_model=(os.getenv("GLM_MODEL") or DEFAULT_GLM_MODEL).strip(),
        max_rounds=max(1, max_rounds),
    )
