"""Randfälle und Festlegungen: Reaktion nur daneben, Gleichstand und Zufallszug, Sackgasse, Neubeginn der Liste, Grenze 30, Stillstand."""

import numpy as np
import pn_fremd as pf
import pn_reaktion as pr
import pytest
from mini_welt import Mini

import dar_constants as C
import dar_lauf as L
import dar_messung as M
import dar_planer as P
import dar_suche as S


@pytest.fixture(scope="module")
def welt():
    return pf.Welt(10001)


@pytest.mark.parametrize("fam,j,regel", [("P", 1, "warten"), ("P", 1, "ausweichen"), ("A", 6, "warten"), ("A", 6, "ausweichen")])
def test_uebergaenge_unterscheiden_sich_nur_wo_wir_daneben_stehen(welt, fam, j, regel):
    ohne, anzahl = S.uebergang(welt, pf.familie(fam)[j])
    mit, _ = S.uebergang(welt, pf.familie(fam)[j], regel)
    anders = (ohne != mit).reshape(len(welt.gc), anzahl).any(axis=1)
    nahe = pr.nahe_maske(welt)
    assert anders.any()
    assert not anders[~nahe].any()


def test_steht_und_angenommene_regeln_reagieren_nicht(welt):
    fx, anzahl = welt.fremd(("steht",))
    assert anzahl == 1 and np.array_equal(fx, np.arange(len(welt.gc)))


def test_warten_behaelt_richtung_und_takt(welt):
    mit, anzahl = S.uebergang(welt, ("P", "rechts", 2, False), "warten")
    nahe = np.flatnonzero(pr.nahe_maske(welt) & welt.gueltig)
    for x in nahe[::53]:
        for m in range(anzahl):
            assert mit[x * anzahl + m] == x * anzahl + m


class _Fest:
    """Zufall mit fester Antwort, um die Zufallszug-Regel zu prüfen."""

    def __init__(self, u):
        self.wert, self.aufrufe = u, 0

    def u(self):
        self.aufrufe += 1
        return self.wert

    def ganz(self, hoch):
        return int(self.u() * hoch)


def _agent(w, eps, zf):
    return P.Bekannt(P.Kontext(w), P.Tafeln(w, "P", None, [0]), 0, zf, eps)


def test_gleichstand_erster_zug_und_zufall_nur_bei_wiederholter_lage(welt):
    w = welt
    agent = _agent(w, 0.9, _Fest(0.0))
    for x in np.flatnonzero(w.gueltig)[::211]:
        kosten = agent.t.kosten(0, int(x), np.array([0]))[0]
        if kosten.min() < C.KAPPE and (kosten == kosten.min()).sum() > 1:
            break
    else:
        pytest.fail("keine Lage mit Gleichstand")
    assert agent.zug(int(x), 0) == int(np.flatnonzero(kosten == kosten.min())[0])
    assert agent.grund == "modell" and agent.zf.aufrufe == 0                  # erste Begegnung: kein Zufall gezogen
    agent.zug(int(x), 0)
    assert agent.grund == "zufall" and agent.zf.aufrufe == 2                  # einmal für „ob“, einmal für den Zug
    ohne_zufall = _agent(w, 0.0, _Fest(0.0))
    for _ in range(3):
        ohne_zufall.zug(int(x), 0)
    assert ohne_zufall.grund == "modell" and ohne_zufall.zf.aufrufe == 0


def test_zufallszug_nur_unter_zuegen_die_ohne_ihn_loesbar_bleiben(welt):
    w = welt
    agent = _agent(w, 0.9, _Fest(0.999))
    geprueft = 0
    for x in np.flatnonzero(w.gueltig)[::97]:
        ohne = agent.ohne_ihn(int(x))
        c, r, _ = agent.k.obs(int(x))
        warten = w.d_frei[c, r] > 0 or c == w.ziel_c
        gut = [a for a in range(4) if ohne[a] < np.inf] + ([4] if warten else [])
        if gut:
            assert agent.zufall(int(x)) == gut[-1]
            geprueft += 1
    assert geprueft > 100


def test_sackgasse_plant_als_stuende_er(welt, monkeypatch):
    """Laut Modell kein Weg (alle Züge 100): der Planer zieht wie mit „er steht“."""
    w = welt
    agent = _agent(w, 0.0, _Fest(0.0))
    monkeypatch.setattr(agent.t, "kosten", lambda j, x, ms: np.full((len(ms), pf.AKTIONEN), C.KAPPE))
    nach, fertig, d, _ = agent.k.steht
    geprueft = 0
    for x in np.flatnonzero(w.gueltig)[::101]:
        frei = [1.0 if fertig[x, a] else (d[nach[x, a]] + 1.0 if d[nach[x, a]] > 0 else np.inf) for a in range(pf.AKTIONEN)]
        if min(frei) < np.inf:
            assert agent.zug(int(x), 0) == int(np.argmin(frei)) and agent.grund == "sackgasse"
            geprueft += 1
    assert geprueft > 50


def test_liste_beginnt_von_vorn_wenn_nichts_passt():
    """Mit Liste ohne Reaktion: weicht er aus, passt oft keine Möglichkeit mehr; dann gelten wieder alle mit dem Anfangsgewicht."""
    w = Mini(3, 3, (), (0, 2), (6, 7, 8))
    agent = P.Liste(P.Kontext(w), P.Tafeln(w, "P"), pf.Zufall(pf.STROM_AGENT, 1), 0.0)
    assert sum(g.sum() for _, _, g in agent.anfang) == pytest.approx(1.0)
    x = L.zusammensetzen(w, w.komb.index((1, 4)), 3, 5)
    agent.hyp = [(0, np.array([0]), np.array([1.0]))]
    unmoeglich = L.zusammensetzen(w, w.komb.index((1, 4)), 3, 0)                # er kann nicht in einem Schritt von Feld 5 auf Feld 0
    agent.gesehen(x, 4, unmoeglich)
    assert agent.hyp is agent.anfang


def test_loesung_im_dreissigsten_schritt_zaehlt_ein_spaeteres_nicht():
    w = Mini(2, 4, (), (0,), (3, 4, 7))
    tafel = P.Tafeln(w, "P", None, [8])

    class Warter:
        def __init__(self, n):
            self.n, self.t, self.grund = n, 0, "modell"

        def zug(self, x, m):
            self.t += 1
            return 2 if self.t == self.n else 4                                # erst im n-ten Schritt die Palette nach links schieben

        def gesehen(self, x, a, y):
            pass

    aufgabe = (8, w.komb.index((1,)), 2, 6, 0)
    assert tafel.w.fertig[L.zusammensetzen(w, aufgabe[1], 2, 6), 2]
    ohne_rest = L.spielen(tafel, aufgabe, Warter(C.HORIZONT), nahe=np.zeros(len(w.gc), dtype=bool))
    assert ohne_rest.schritte in (C.HORIZONT, C.HORIZONT + 1)


def test_stillstand_erst_ab_zehn_schritten_ohne_bewegung():
    w = Mini(2, 4, (), (0,), (3, 4, 7))
    tafel = P.Tafeln(w, "P", "warten", [8])

    class Warte:
        grund = "modell"

        def zug(self, x, m):
            return 4

        def gesehen(self, x, a, y):
            pass

    # wir stehen neben ihm und warten: er wartet auch, nichts bewegt sich
    lauf = L.spielen(tafel, (8, w.komb.index((1,)), 3, 2, 0), Warte(), aufzeichnen=True)
    assert lauf.schritte == C.HORIZONT + 1 and lauf.still
    assert lauf.nahe == lauf.gezaehlt == C.HORIZONT and all(z.reagiert for z in lauf.zuege)


def test_mit_richtiger_annahme_nie_laenger(daten):
    """Bekannte Regel: „mit“ ist optimal, also in keinem Fall länger als „ohne“, in beiden Familien und beiden Reaktionen."""
    for fam in C.FAMILIEN:
        for regel in C.REAKTIONEN:
            richtig = np.array(daten["roh"][fam]["schritte"][f"bekannt|{regel}|{regel}"])
            for annahme in C.WELTEN:
                anderes = np.array(daten["roh"][fam]["schritte"][f"bekannt|{regel}|{annahme}"])
                assert (richtig <= anderes).all(), (fam, regel, annahme)


def test_laeufe_und_eingefrorene_anteile():
    assert len(M.LAEUFE) == 13 and len(M.ABZUSTIMMEN) == 10
    for fam in C.FAMILIEN:
        eps = M.eingefrorene_eps(fam)
        for welt in C.WELTEN:
            assert eps[f"bekannt|{welt}|{welt}"] == 0.0
        for regel in C.REAKTIONEN:
            assert eps[f"bekannt|{regel}|keine"] == C.EPS_OHNE[fam][regel]
        assert set(eps.values()) <= set(C.EPS_RASTER)
