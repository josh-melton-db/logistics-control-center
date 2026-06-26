"""Repo-wide Databricks LLM endpoint defaults."""

from __future__ import annotations

import os

DEFAULT_DATABRICKS_LLM_ENDPOINT = "databricks-llama-4-maverick"
CANONICAL_DATABRICKS_LLM_ENV_VAR = "DATABRICKS_LLM_ENDPOINT"


def resolve_databricks_llm_endpoint(*legacy_env_vars: str) -> str:
    """Resolve the canonical Databricks LLM endpoint, keeping legacy env vars working."""
    for env_var in (CANONICAL_DATABRICKS_LLM_ENV_VAR, *legacy_env_vars):
        value = os.getenv(env_var)
        if value:
            return value
    return DEFAULT_DATABRICKS_LLM_ENDPOINT
