"""Die Zahlen der README und der Seite: aus den Rohdaten neu berechnet, je Familie ein Lager neu gemessen, die Kopie aus Stück 10 gegen ihre Quellen
(wenn sie daneben liegen) und jede Tabelle der README gegen `dar_zahlen.json`. Nicht im Test: die Rechenzeit je Klick."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pn_fremd as pf
import pytest

import dar_constants as C
import dar_evaluation as E
import dar_messung as M

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
FLACH = " ".join(README.split())
FAMILIE = {"P": "Patrouille", "A": "Aufträge"}


def test_alle_bloecke_folgen_aus_den_rohdaten(daten):
    neu = json.loads(json.dumps(E.auswertung(daten["roh"])))
    for block, wert in neu.items():
        assert daten[block] == wert, block
    for fam in C.FAMILIEN:
        assert np.array(daten["roh"][fam]["schritte"]["liste|warten|mit"]).shape == (30, C.FAELLE)
        assert daten["abstimmung"][fam] == M.eingefrorene_eps(fam)


@pytest.mark.parametrize("fam,nummer", [("P", 10000), ("A", 10017)])
def test_ein_lager_neu_gemessen(daten, fam, nummer):
    neu = M.messe_lager(nummer, fam, M.eingefrorene_eps(fam))
    i = nummer - C.LAGER_ERSTES
    for name, schritte in neu["schritte"].items():
        assert list(schritte) == daten["roh"][fam]["schritte"][name][i], name


def test_voreinstellung_nach_der_festen_regel(daten):
    """Erstes Paar (Lager, Verhalten; „weicht aus“): mit Reaktion höchstens 15 Schritte, ohne mindestens 3 mehr oder nicht gelöst."""
    for i, lager in enumerate(C.LAGER):
        for fam in C.FAMILIEN:
            s = daten["roh"][fam]["schritte"]
            for j in range(C.MITGLIEDER):
                mit = s["bekannt|ausweichen|ausweichen"][i][j * C.JE]
                ohne = s["bekannt|ausweichen|keine"][i][j * C.JE]
                if mit <= 15 and (ohne > C.HORIZONT or ohne - mit >= 3):
                    assert C.VORGABE == (lager, f"{fam}{j + 1}", "ausweichen")
                    return
    pytest.fail("kein Fall erfüllt die Regel")


def test_tabellen_bekannt_und_liste(daten):
    for variante in ("bekannt", "liste"):
        for fam in C.FAMILIEN:
            for regel in C.REAKTIONEN:
                z = daten["reaktion"][fam][regel][variante]
                zeile = (f"| {FAMILIE[fam]}, {C.REAKTION_NAME[regel]} | {E.zahl(z['mit']['wert'])} % | {E.zahl(z['ohne']['wert'])} % | "
                         f"{E.pm(z['diff'])} |")
                assert zeile in README, zeile


def test_tabelle_falsche_annahme(daten):
    for fam in C.FAMILIEN:
        block = README.split(f"| {FAMILIE[fam]} | reagiert nicht | wartet | weicht aus |")[1].split("\n\n")[0]
        for welt in C.WELTEN:
            zellen = []
            for annahme in C.WELTEN:
                wert = E.zahl(daten["falsch"][fam][welt][annahme]["wert"])
                zellen.append(f"**{wert}**" if welt == annahme else wert)
            assert f"| {C.REAKTION_NAME[welt]} | " + " | ".join(zellen) + " |" in block, (fam, welt)


def test_tabellen_der_eingefrorenen_anteile():
    """Die zwei Anteil-Tabellen der README stimmen mit den Konstanten."""
    def a(x):
        return "0" if x == 0 else E.zahl(x)

    for welt in C.WELTEN:
        zellen = [" / ".join(a(C.EPS_FALSCH[fam][welt][x]) for x in C.WELTEN) for fam in C.FAMILIEN]
        assert f"| {C.REAKTION_NAME[welt]} | {zellen[0]} | {zellen[1]} |" in README, welt
    for welt in C.REAKTIONEN:
        zellen = [f"{a(C.EPS_LISTE_MIT[fam][welt])} / {a(C.EPS_LISTE_OHNE[fam][welt])}" for fam in C.FAMILIEN]
        assert f"| {C.REAKTION_NAME[welt]} | {zellen[0]} | {zellen[1]} |" in README, welt


def test_saetze_zur_falschen_annahme(daten):
    f = daten["falsch"]
    falsche = [f[fam][w][a]["minus_richtig"] for fam in C.FAMILIEN for w in C.WELTEN for a in C.WELTEN if w != a]
    assert len(falsche) == 12 and all(-d["wert"] > 2 * d["se"] for d in falsche)
    werte = [-d["wert"] for d in falsche]
    assert f"({E.zahl(min(werte))} bis {E.zahl(max(werte))} Punkte)" in FLACH
    ohne_reaktion = [-f[fam]["keine"][a]["minus_richtig"]["wert"] for fam in C.FAMILIEN for a in C.REAKTIONEN]
    assert f"({E.zahl(min(ohne_reaktion))} bis {E.zahl(max(ohne_reaktion))} Punkte)" in FLACH
    p, a = (f[fam]["warten"]["ausweichen"]["minus_keine"] for fam in C.FAMILIEN)
    assert f"{E.pm(p)} (Patrouille) und {E.pm(a)} (Aufträge)" in FLACH
    assert all(d["wert"] < -2 * d["se"] for d in (p, a))
    p, a = (f[fam]["ausweichen"]["warten"]["minus_keine"] for fam in C.FAMILIEN)
    assert f"(+{E.zahl(p['wert'])} ± {E.zahl(p['se'])} und +{E.zahl(a['wert'])} ± {E.zahl(a['se'])})" in FLACH
    assert all(d["wert"] > 2 * d["se"] for d in (p, a))
    h = daten["ausweichen_hilft"]
    assert all(h[fam]["wert"] > 2 * h[fam]["se"] for fam in C.FAMILIEN)
    assert f"({E.pm(h['P'])} und {E.pm(h['A'])} Punkte)" in FLACH


def test_saetze_zu_den_zaehlungen(daten):
    z = daten["zaehlungen"]
    zellen = [z[fam][r] for fam in C.FAMILIEN for r in C.REAKTIONEN]
    assert all(c["nur_ohne"] == 0 and c["laenger"] == 0 for c in zellen)
    ohne = [daten["reaktion"][fam][r]["bekannt"]["ohne"]["wert"] for fam in C.FAMILIEN for r in C.REAKTIONEN]
    assert f"{min(ohne):.0f} bis {max(ohne):.0f} % gelöst" in FLACH
    nahe = [c["nahe_prozent"] for c in zellen]
    assert f"in {E.zahl(min(nahe))} bis {E.zahl(max(nahe))} % der Schritte" in FLACH
    anteile = {(fam, r): 100 * z[fam][r]["still_ohne"] / z[fam][r]["ungeloest_ohne"] for fam in C.FAMILIEN for r in C.REAKTIONEN}
    groesster = max(anteile, key=anteile.get)
    c = z[groesster[0]][groesster[1]]
    assert groesster == ("P", "warten")
    assert f"höchstens {E.zahl(anteile[groesster])} % (Patrouille wartet: {c['still_ohne']} von {c['ungeloest_ohne']})" in FLACH
    bezug = {(fam, r): z[fam][r]["still_ohne"] / z[fam][r]["nur_mit"] for fam in C.FAMILIEN for r in C.REAKTIONEN}
    assert max(bezug, key=bezug.get) == ("A", "warten") and bezug[("A", "warten")] <= 1 / 3
    assert f"höchstens ein Drittel davon (Aufträge wartet: {z['A']['warten']['still_ohne']} gegen {z['A']['warten']['nur_mit']})" in FLACH


def test_vorsprung_beim_ausweichen_nach_schiebenden(daten):
    """Die Zahlen „schiebend / nicht schiebend“ zum Vorsprung der Welt „weicht aus“ gegenüber „reagiert nicht“, aus den Rohdaten."""
    teile = {}
    for fam in C.FAMILIEN:
        s = daten["roh"][fam]["schritte"]
        d = E.geloest(s["bekannt|ausweichen|ausweichen"]) - E.geloest(s["bekannt|keine|keine"])
        for schiebt in (0, 1):
            spalten = [e for e in range(C.FAELLE) if pf.familie(fam)[e // C.JE][3] == bool(schiebt)]
            teile[fam, schiebt] = E.mittel_se(d[:, spalten])["wert"]
    text = (f"(+{E.zahl(teile['P', 1])} und +{E.zahl(teile['A', 1])} Punkte) als bei nicht schiebenden "
            f"(+{E.zahl(teile['P', 0])} und +{E.zahl(teile['A', 0])})")
    assert text in FLACH


def test_handbeispiel_und_grenzen_stehen_im_text():
    assert "mit 3, 5, 3, 3, 3; ohne 6, 5, 6, 6, 6" in FLACH
    assert "**gesucht, nicht zufällig**" in README
    assert C.HORIZONT == 30 and "höchstens 30 Schritten" in FLACH
    assert f"Lagern {C.ABSTIMM_LAGER[0]} bis {C.ABSTIMM_LAGER[-1]}" in FLACH
    assert f"Testlager {C.LAGER[0]} bis {C.LAGER[-1]}" in FLACH and "1080 Aufgaben je Familie" in FLACH


def test_tabelle_was_nehme_ich_wann(daten):
    """Jede Zeile der README hat dieselben Zahlen wie die Tabelle der Seite."""
    zeilen = E.wegweiser_zeilen(daten["wegweiser"]["werte"], daten["reaktion"], daten["wegweiser"]["aufteilung_A"])
    block = README.split("### Was nehme ich wann?")[1].split("\n## ")[0]
    reihen = [r for r in block.splitlines() if r.startswith("| Er ")]
    assert len(reihen) == len(zeilen) == 6
    for reihe, z in zip(reihen, zeilen):
        spalten = [s.strip() for s in reihe.strip("|").split("|")]
        assert spalten[2:] == [z["P"], z["A"]], reihe
        assert z["nehmen"].split("**")[1] in spalten[1] if "**" in z["nehmen"] else True


def test_satz_zum_vorsprung_bei_schiebenden(daten):
    s, n = (daten["wegweiser"]["aufteilung_A"][k] for k in ("diff_schiebt", "diff_schiebt_nicht"))
    assert s["wert"] > 2 * s["se"] and not n["wert"] > 2 * n["se"]
    assert f"({E.pm(s)} Punkte)" in FLACH and f"({E.pm(n)})" in FLACH


def test_wegweiser_gleich_seinen_quellen(daten):
    block = daten["wegweiser"]
    assert block["demo"] == "wer-ist-der-andere-demo" and block["commit"].startswith("5aafa29")
    quelle = ROOT.parent / block["demo"] / "wda_zahlen.json"
    if not quelle.exists():
        pytest.skip("Nachbar-Demo nicht vorhanden (CI)")
    text = quelle.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == block["sha256_wda_zahlen"]
    wda = json.loads(text)
    assert block["werte"] == wda["wegweiser"]
    assert block["aufteilung_A"] == {k: wda["ohne_liste"]["A"][k] for k in ("diff_schiebt", "diff_schiebt_nicht")}
    for fam in C.FAMILIEN:                      # dieselben Aufgaben ohne Reaktion: beide Demos kommen auf dieselbe Zahl
        assert daten["falsch"][fam]["keine"]["keine"]["wert"] == pytest.approx(wda["lohnt"][fam]["alle"]["bekannt"]["wert"])
    uah = ROOT.parent / "um-den-anderen-herum-demo" / "uah_zahlen.json"
    if uah.exists():
        u = json.loads(uah.read_text(encoding="utf-8"))
        for fam in C.FAMILIEN:
            assert block["werte"][fam]["steht"]["wert"] == pytest.approx(u["steht"][fam]["geloest"]["wert"])
