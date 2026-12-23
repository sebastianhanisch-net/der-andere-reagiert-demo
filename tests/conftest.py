"""Gemeinsame Pfade (Demo und Test-Hilfsmodule `orakel_welt`, `mini_welt`) und die eingefrorenen Zahlen als Fixture."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(scope="session")
def daten():
    import dar_evaluation

    return dar_evaluation.lade()
