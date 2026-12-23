"""Permalink: Werte aus der Adresszeile werden auf die Grenzen begrenzt, Unbekanntes übergangen. Presets gibt es nicht (Plan)."""

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

import dar_constants as C
import dar_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _mit(**params):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_adresszeile_setzt_die_regler():
    at = _mit(lager="10007", verhalten="A2", reaktion="warten")
    assert at.slider(key="lager_slider").value == 10007
    assert at.selectbox(key="verhalten_select").value == "A2" and at.radio(key="reaktion_radio").value == "warten"


def test_werte_ausserhalb_werden_begrenzt_unbekannte_uebergangen():
    at = _mit(lager="99999", verhalten="Z9", reaktion="rennt")
    assert at.slider(key="lager_slider").value == C.LAGER_LETZTES
    assert at.selectbox(key="verhalten_select").value == C.VORGABE[1]
    assert at.radio(key="reaktion_radio").value == C.VORGABE[2]


def test_verhalten_codes():
    assert len(P.VERHALTEN) == 24 and P.VERHALTEN[0] == "P1" and P.VERHALTEN[-1] == "A12"
    assert P.verhalten_zerlegen("A12") == ("A", 11)
