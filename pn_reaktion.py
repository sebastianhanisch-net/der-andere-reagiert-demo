"""Der fremde Stapler reagiert auf unseren (Stück 4). Regeln wie in der Vormessung V1, dort vor dem ersten Lauf festgelegt.

"Nahe" = unser Stapler steht nach unserem Zug auf einem Nachbarfeld des fremden. Ist er nicht nahe, gilt unverändert die Regel seines Mitglieds.
  warten      Er tut in diesem Schritt nichts; Richtung bzw. Auftrag und Takt bleiben.
  ausweichen  Er fährt ein Feld von uns weg (zuerst geradeaus von uns weg, sonst erstes freie Nachbarfeld in der Reihenfolge oben, unten,
              links, rechts; frei = kein Rand, Regal, Palette, nicht unser Stapler). Geht nichts, bleibt er stehen. Familie P: er blickt danach
              in die Ausweichrichtung. Der Takt läuft weiter.

ReaktionsWelt(nummer, regel) verhält sich wie pn_fremd.Welt, nur fremd() und damit modell() enthalten die Reaktion."""

import numpy as np

import pn_fremd as pf

WEG = np.array([1, 0, 3, 2])   # Gegenrichtung zu oben, unten, links, rechts
REGELN = ("warten", "ausweichen")


def nahe_maske(w):
    nahe = np.zeros(len(w.gc), dtype=bool)
    for a in range(4):
        nahe |= w.nbr[w.gs, a] == w.gr
    return nahe


def reagiere(w, mit, fx, M, regel):
    """Übergangstabelle mit Reaktion: nur die Zustände, in denen unser Stapler nahe ist, werden überschrieben."""
    n, F = len(w.gc), w.F
    aus = fx.reshape(n, M).copy()
    idx = np.flatnonzero(nahe_maske(w) & w.gueltig)
    c, r, s = w.gc[idx], w.gr[idx], w.gs[idx]
    basis = 4 if mit[0] == "P" else 2
    takt = mit[2]
    if regel == "warten":
        for m in range(M):
            aus[idx, m] = idx * M + m
        return aus.ravel()
    assert regel == "ausweichen", regel
    uns = np.full(len(idx), -1)
    for a in range(4):
        uns = np.where(w.nbr[s, a] == r, a, uns)
    wahl = np.full(len(idx), -1)
    s2 = s.copy()
    for d in (WEG[uns], np.zeros_like(uns), np.ones_like(uns), np.full_like(uns, 2), np.full_like(uns, 3)):
        t = w.nbr[s, d]
        t_ = np.maximum(t, 0)
        frei = (wahl < 0) & (t >= 0) & (t != r) & ~w.hat[c, t_]
        wahl = np.where(frei, d, wahl)
        s2 = np.where(frei, t_, s2)
    for m in range(M):
        richtung, phase = m % basis, m // basis
        phase2 = 1 - phase if takt == 2 else 0
        neu = np.where((wahl >= 0) & (mit[0] == "P"), wahl, richtung)
        aus[idx, m] = ((c * F + r) * F + s2) * M + neu + basis * phase2
    return aus.ravel()


class ReaktionsWelt(pf.Welt):
    def __init__(self, nummer, regel, **kw):
        super().__init__(nummer, **kw)
        self.regel = regel

    def fremd(self, mitglied):
        fx, M = super().fremd(mitglied)
        if mitglied[0] in ("P", "A"):                      # "steht" und die angenommene Geradeaus-Regel reagieren nicht
            fx = reagiere(self, mitglied, fx, M, self.regel)
        return fx, M
