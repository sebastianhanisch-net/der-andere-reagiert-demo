"""Das Handbeispiel der Seite (2×4 Felder, er weicht aus): 3 Schritte mit, 5 ohne Reaktion, Bewertungen am Start; dieselben Zahlen aus den Tafeln der
Demo, aus dem zweiten Rechenweg und im Text der App."""

from pathlib import Path

import numpy as np
import orakel_welt as O
import pn_fremd as pf
from mini_welt import Mini

import dar_constants as C
import dar_lauf as L
import dar_planer as P

APP_TEXT = " ".join((Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8").split())
MITGLIED = ("P", "kehrt", 1, False)
J = pf.familie("P").index(MITGLIED)


def _aufbau():
    w = Mini(2, 4, (), (0,), (3, 4, 7))
    # Stellplatz 0, Palette auf 1, wir auf 3, er auf 2 mit Blick nach links (Richtung 2), Takt 1
    aufgabe = (J, w.komb.index((1,)), 3, 2, 2)
    tafeln = {"mit": P.Tafeln(w, "P", "ausweichen", [J]), "ohne": P.Tafeln(w, "P", None, [J])}
    return w, aufgabe, tafeln


def _spielen(w, aufgabe, tafeln, art):
    agent = P.Bekannt(P.Kontext(w), tafeln[art], J, L.zufall_agent(w, 0), C.EPS_OHNE["P"]["ausweichen"] if art == "ohne" else 0.0)
    return L.spielen(tafeln["mit"], aufgabe, agent, plan_tafel=tafeln[art], aufzeichnen=True)


def test_mit_drei_ohne_fuenf_schritte():
    w, aufgabe, tafeln = _aufbau()
    mit, ohne = (_spielen(w, aufgabe, tafeln, a) for a in ("mit", "ohne"))
    assert [C.AKTION_NAME[z.aktion] for z in mit.zuege] == ["oben", "links", "links"]
    assert [C.AKTION_NAME[z.aktion] for z in ohne.zuege] == ["unten", "oben", "links", "oben", "links"]
    assert (mit.schritte, ohne.schritte) == (3, 5)
    assert mit.zufallszuege() == ohne.zufallszuege() == 0                        # keine Lage wiederholt sich
    assert mit.zuege[0].reagiert and mit.zuege[0].er_danach == 6                 # „oben“ gegen den Rand: er weicht nach unten aus


def test_bewertung_am_start():
    w, aufgabe, tafeln = _aufbau()
    x = L.zusammensetzen(w, aufgabe[1], 3, 2)
    for art, soll in (("mit", [3, 5, 3, 3, 3]), ("ohne", [6, 5, 6, 6, 6])):
        werte = tafeln[art].kosten(J, x, np.array([2]))[0]
        assert [int(v) for v in werte] == soll
    lager = O.Lager(w)
    start = O.aufgabe_lesen(w, aufgabe)
    assert O.werte_modell(lager, MITGLIED, *start, "ausweichen") == [3, 5, 3, 3, 3]
    assert O.werte_modell(lager, MITGLIED, *start, None) == [6, 5, 6, 6, 6]


def test_die_app_nennt_genau_diese_zahlen():
    assert "Mit Reaktion, 3 Schritte:" in APP_TEXT and "Ohne Reaktion, 5 Schritte:" in APP_TEXT
    assert "unten, oben, links, oben, links" in APP_TEXT
    assert "mit 3, 5, 3, 3, 3; ohne 6, 5, 6, 6, 6." in APP_TEXT
