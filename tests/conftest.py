"""Shared fixtures. schedule.json and team.json are real answers of ESPN for
Manchester City (2026-12-13), reduced to the fields the integration reads."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom integrations in every test."""
    yield


@pytest.fixture
def schedule() -> dict:
    return json.loads((FIXTURES / "schedule.json").read_text(encoding="utf-8"))


@pytest.fixture
def team() -> dict:
    return json.loads((FIXTURES / "team.json").read_text(encoding="utf-8"))
