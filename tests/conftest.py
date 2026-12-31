"""Shared pytest fixtures and configuration."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def ensure_logs_dir():
    os.makedirs("logs", exist_ok=True)
    yield
