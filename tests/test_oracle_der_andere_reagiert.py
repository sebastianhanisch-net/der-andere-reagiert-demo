"""Orakel: ein zweiter, unabhängig geschriebener Rechenweg (`orakel_welt.py`: Punkte statt Feldnummern, Paletten als Menge, Vorwärtssuchen statt
Rückwärtstabellen, Gewichte als Brüche) gegen den Kern, die schnelle Suche und die beiden Planer."""

from itertools import product

import numpy as np
import orakel_welt as O
import pn_fremd as pf
import pytest
from mini_welt import Mini

import dar_constants as C
import dar_lauf as L
import dar_planer as P
import dar_suche as S


@pytest.fixture(scope="module")
def welt():
    return pf.Welt(10000)


@pytest.mark.parametrize("fam,j", [(fam, j) for fam in C.FAMILIEN for j in range(C.MITGLIEDER)])
def test_uebergang_mit_und_ohne_reaktion_wie_der_zweite_rechenweg(welt, fam, j):
    """Zufällige Lagen, die Hälfte mit ihm neben uns: unser Zug und sein Schritt, Tabelle gegen Regel, in allen drei Welten."""
    w, mitglied = welt, pf.familie(fam)[j]
    lager = O.Lager(w)
    zf = np.random.default_rng(1000 * j + (0 if fam == "P" else 1))
    for regel in (None, "warten", "ausweichen"):
        fx, anzahl = S.uebergang(w, mitglied, regel)
        geprueft = nebenan = 0
        while geprueft < 120:
            c, r, s = (int(v) for v in (zf.integers(w.C), zf.integers(w.F), zf.integers(w.F)))
            if geprueft % 2:                                                                   # jede zweite Lage: er ist neben uns
                nachbarn = [int(t) for t in w.nbr[r] if t >= 0]
                s = nachbarn[int(zf.integers(len(nachbarn)))]
            m, a = int(zf.integers(anzahl)), int(zf.integers(5))
            x = L.zusammensetzen(w, c, r, s)
            if not w.gueltig[x]:
                continue
            geprueft += 1
            paletten, wir, er = O.aufgabe_lesen(w, (j, c, r, s, m))[:3]
            p, neu_wir = O.unser_zug(lager, paletten, wir, er, a)
            assert bool(w.fertig[x, a]) == (p == lager.ziele)
            nebenan += O.nahe(lager, neu_wir, er)
            if p != lager.ziele:
                p2, er2, m2 = O.welt_schritt(lager, mitglied, p, neu_wir, er, m, regel)
                y, m_ist = divmod(int(fx[int(w.mitte[x, a]) * anzahl + m]), anzahl)
                paletten_ist, wir_ist, er_ist = L.zerlegen(w, y)
                assert (frozenset(O.punkt(w, f) for f in paletten_ist), O.punkt(w, wir_ist), O.punkt(w, er_ist), m_ist) == (p2, neu_wir, er2, m2), (
                    regel, c, r, s, m, a)
        assert nebenan >= 30


@pytest.mark.parametrize("fam,j,regel", [("P", 0, "ausweichen"), ("P", 7, "warten"), ("A", 3, "warten"), ("A", 11, "ausweichen")])
def test_schnelle_suche_gleich_dem_kern(welt, fam, j, regel):
    fx, anzahl = S.uebergang(welt, pf.familie(fam)[j], regel)
    nach, fertig, d, _ = S.modell(welt, fx, anzahl)
    kern = pf.suche_rueckwaerts(nach, fertig, np.repeat(welt.gueltig, anzahl))
    assert np.array_equal(d, kern)
    assert np.array_equal(nach[::97], fx.reshape(len(welt.gc), anzahl)[welt.mitte].transpose(0, 2, 1).reshape(-1, 5)[::97])


@pytest.mark.parametrize("fam,regel", [("P", "ausweichen"), ("P", "warten"), ("A", "ausweichen"), ("A", "warten")])
def test_planer_mit_bekannter_regel_wie_der_zweite_rechenweg(welt, fam, regel):
    """Mit und ohne Reaktion: Zugfolge und Schrittzahl auf den ersten beiden Aufgaben je ausgewähltem Verhalten."""
    w = welt
    lager = O.Lager(w)
    kontext = P.Kontext(w)
    aufgaben = L.aufgaben(w, fam)
    for j in (0, 5):
        mitglied = pf.familie(fam)[j]
        tafeln = {True: P.Tafeln(w, fam, regel, [j]), False: P.Tafeln(w, fam, None, [j])}
        for e in (j * C.JE, j * C.JE + 1):
            for mit, eps in ((True, 0.0), (False, C.EPS_OHNE[fam][regel])):
                agent = P.Bekannt(kontext, tafeln[mit], j, L.zufall_agent(w, e), eps)
                ist = L.spielen(tafeln[True], aufgaben[e], agent, aufzeichnen=True)
                start = O.aufgabe_lesen(w, aufgaben[e])
                zweiter = O.Bekannt(lager, mitglied, regel if mit else None, eps, (w.nummer * 64 + e) % 65536)
                n, zuege = O.spiele(lager, mitglied, regel, *start, zweiter)
                assert (ist.schritte, [z.aktion for z in ist.zuege]) == (n, zuege), (j, e, mit)


def _mini_lagen(w, mitglied, anzahl_lagen, saat):
    zf = np.random.default_rng(saat)
    ohne_er = np.flatnonzero(w.d_frei.ravel() > 0)
    basis = 4 if mitglied[0] == "P" else 2
    for _ in range(anzahl_lagen):
        x = int(ohne_er[zf.integers(len(ohne_er))])
        c, r = divmod(x, w.F)
        freie = [f for f in range(w.F) if f != r and not w.hat[c, f]]
        yield c, r, freie[int(zf.integers(len(freie)))], int(zf.integers(basis * mitglied[2]))


MINI = [(2, 4, (), (0,), (3, 4, 7)), (3, 3, (), (0, 2), (6, 7, 8)), (3, 3, (4,), (0,), (2, 6, 8))]


@pytest.mark.parametrize("h,b,regale,ziele,stationen", MINI)
def test_liste_auf_kleinen_lagern_wie_die_bruchrechnung(h, b, regale, ziele, stationen):
    """Der Planer mit der Liste (mit und ohne Reaktion) gegen die Rechnung mit Brüchen; die wirkliche Welt reagiert."""
    w = Mini(h, b, regale, ziele, stationen)
    lager = O.Lager(w)
    kontext = P.Kontext(w)
    fam = "A" if len(ziele) == 1 else "P"
    liste = pf.familie(fam)
    welten = {regel: P.Tafeln(w, fam, regel) for regel in C.REAKTIONEN}
    ohne = P.Tafeln(w, fam)
    n_geprueft = 0
    for regel, j, mit, eps in (("ausweichen", 1, True, 0.3), ("ausweichen", 4, False, 0.9), ("warten", 7, True, 0.6), ("warten", 2, False, 0.0)):
        for k, (c, r, s, m) in enumerate(_mini_lagen(w, liste[j], 3, 100 * j + len(ziele))):
            aufgabe = (j, c, r, s, m)
            zf = pf.Zufall(pf.STROM_AGENT, 50 + k)
            agent = P.Liste(kontext, welten[regel] if mit else ohne, zf, eps)
            ist = L.spielen(welten[regel], aufgabe, agent, aufzeichnen=True)
            zweiter = O.Liste(lager, liste, regel if mit else None, eps, 50 + k)
            n, zuege = O.spiele(lager, liste[j], regel, *O.aufgabe_lesen(w, aufgabe), zweiter)
            assert (ist.schritte, [z.aktion for z in ist.zuege]) == (n, zuege), (regel, j, mit, k)
            n_geprueft += 1
    assert n_geprueft == 12


@pytest.mark.parametrize("regel", [None, "warten", "ausweichen"])
def test_abstand_gleich_der_aufzaehlung_aller_zugfolgen(regel):
    """Auf 2×4 Feldern: kürzeste Zugfolge bis 5 Schritte durch Aufzählen aller 5^n Folgen, gegen die Rückwärtssuche."""
    w = Mini(2, 4, (), (0,), (3, 4, 7))
    lager = O.Lager(w)
    mitglied = pf.familie("P")[4]
    fx, anzahl = S.uebergang(w, mitglied, regel)
    d = S.modell(w, fx, anzahl)[2]
    geprueft = 0
    for c, r, s, m in _mini_lagen(w, mitglied, 25, 7):
        start = O.aufgabe_lesen(w, (0, c, r, s, m))
        soll = int(d[L.zusammensetzen(w, c, r, s) * anzahl + m])
        bisher = None
        for n in range(1, 6):
            for folge in product(range(5), repeat=n):
                paletten, wir, er, m_ = start
                for a in folge:
                    paletten, wir = O.unser_zug(lager, paletten, wir, er, a)
                    if paletten == lager.ziele:
                        break
                    paletten, er, m_ = O.welt_schritt(lager, mitglied, paletten, wir, er, m_, regel)
                if paletten == lager.ziele:
                    bisher = n
                    break
            if bisher:
                break
        assert bisher == (soll if 0 < soll <= 5 else None), (c, r, s, m, soll)
        geprueft += 1
    assert geprueft == 25
