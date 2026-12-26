"""End-to-End über Streamlits AppTest: Start, Regler an den Grenzen, beide Reaktionen, fester Kopf, genau drei Regler, Abschnitte, Abbildung."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import dar_constants as C
import dar_evaluation as E
import dar_fall as F
import dar_presets as P
import dar_visualization as V

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_genau_die_drei_regler_stehen_in_der_seitenleiste():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS)
    assert not list(at.button)


def test_titel_im_festen_kopf_und_die_abschnitte_in_der_reihenfolge_des_plans():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value == "↔️ Der andere reagiert auf uns"
    texte = [s.value for s in at.subheader]
    assert [t[:1] for t in texte] == ["🔬", "🔬", "🔬", "🚧", "W"]
    assert texte[-1] == "Was nehme ich wann?"                        # letzter Abschnitt der Seite
    assert [e.label for e in at.expander] == ["💬 In einfachen Worten", "So funktioniert Der andere reagiert auf uns", "📐 Mathematische Formulierung"]
    assert len(at.metric) == 2


def test_voreinstellung_zeigt_gesparte_schritte():
    at = _app()
    assert any(s.value.startswith(("Mitrechnen spart", "Ohne Reaktion im Modell")) for s in at.success)


@pytest.mark.parametrize("key,wert", [("lager_slider", 10000), ("lager_slider", 10029), ("verhalten_select", "P12"), ("verhalten_select", "A1"),
                                      ("verhalten_select", "A12"), ("reaktion_radio", "warten")])
def test_regler_an_den_grenzen(key, wert):
    at = _app()
    art = {"lager_slider": at.slider, "verhalten_select": at.selectbox, "reaktion_radio": at.radio}[key]
    art(key=key).set_value(wert).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_familie_und_reaktion_waehlen_die_gezeigten_zahlen(daten):
    at = _app()
    at.selectbox(key="verhalten_select").set_value("A5").run(timeout=TIMEOUT)
    at.radio(key="reaktion_radio").set_value("warten").run(timeout=TIMEOUT)
    z = daten["reaktion"]["A"]["warten"]
    alle = " ".join(x.value for art in (at.success, at.info, at.warning, at.markdown, at.caption) for x in art)
    assert E.verdict_viele(z["bekannt"])[1] in alle
    assert E.satz_liste(z["liste"]) in alle
    assert E.verdict_falsch("warten", daten["falsch"]["A"]["warten"])[1] in alle
    assert "**wartet** (eingestellt)" in alle


def test_permalink_spiegelt_die_regler():
    at = _app()
    at.slider(key="lager_slider").set_value(10003).run(timeout=TIMEOUT)
    assert at.query_params["lager"] in (["10003"], "10003")
    assert at.query_params["reaktion"] in (["ausweichen"], "ausweichen")


@pytest.mark.parametrize("lager,fam,j,regel", [(10000, "P", 0, "ausweichen"), (10004, "A", 3, "warten")])
def test_abbildung_ist_gueltig_und_der_knopf_liegt_unter_dem_schieber(lager, fam, j, regel):
    karte, laeufe = F.ein_fall(lager, fam, j, regel)
    fig = V.build_lauf(karte, laeufe, regel, validieren=True)                  # mit Plotly-Prüfung aller Einträge
    ende = V.schritte_im_bild(laeufe)
    assert len(fig.frames) == ende + 1 <= C.HORIZONT + 1
    schieber, knopf = fig.layout.sliders[0], fig.layout.updatemenus[0]
    assert schieber.len == 1.0 and knopf.y < schieber.y                        # Regler über die volle Breite, Knopf darunter
    assert fig.layout.xaxis.fixedrange and fig.layout.yaxis2.fixedrange
