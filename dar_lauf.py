"""Einen Fall mit einem Planer spielen: erst unser Zug, dann prüfen, ob gelöst, dann sein Schritt nach der wirklichen Welt. Auf Wunsch mit
Aufzeichnung je Schritt für die Abbildung (die Aufzeichnung ruft den Planer nicht anders auf)."""

from dataclasses import dataclass

import pn_fremd as pf
import pn_reaktion as pr

import dar_constants as C


@dataclass(frozen=True)
class Zug:
    """Ein Schritt. `er_danach` = None, wenn die Aufgabe mit unserem Zug gelöst ist (dann fährt er nicht mehr)."""

    nummer: int
    aktion: int
    grund: str                 # „modell“, „zufall“ oder „sackgasse“ (wie der Planer auf den Zug kam)
    paletten: tuple            # nach unserem Zug (vor seinem)
    wir: int
    er_vorher: int
    er_erwartet: object        # Feld, das das Modell des Planers für ihn nach diesem Schritt erwartet; None = keine Erwartung
    paletten_danach: tuple     # nach seinem Zug
    er_danach: object
    reagiert: bool             # nach unserem Zug stand unser Stapler neben ihm (und er reagiert in dieser Welt)
    pausenschritt: bool        # er wäre ohne Reaktion in diesem Schritt gestanden (Takt „jeden zweiten Schritt“)


@dataclass(frozen=True)
class Lauf:
    schritte: int              # Schritte bis gelöst, sonst HORIZONT + 1
    still: bool                # ungelöst und in den letzten STILL_SCHRITTE Schritten bewegte sich keiner
    start: tuple               # (Paletten, unser Feld, sein Feld) als Rasterfelder
    zuege: tuple               # Zug je Schritt, nur mit aufzeichnen=True
    nahe: int                  # Schritte, nach deren eigenem Zug unser Stapler neben ihm stand
    gezaehlt: int              # Schritte, die dabei gezählt wurden

    def geloest(self) -> bool:
        return self.schritte <= C.HORIZONT

    def zufallszuege(self) -> int:
        return sum(1 for z in self.zuege if z.grund == "zufall")


def zerlegen(w, x: int) -> tuple:
    """Zustandsindex x -> (Paletten als Rasterfelder, unser Feld, sein Feld)."""
    c, r, s = divmod(divmod(x, w.F)[0], w.F) + (x % w.F,)
    return tuple(w.frei[i] for i in w.komb[c]), w.frei[r], w.frei[s]


def zusammensetzen(w, c: int, r: int, s: int) -> int:
    return (c * w.F + r) * w.F + s


def aufgaben(w, fam: str) -> list:
    """Die 36 Fälle eines Lagers: (Verhalten j, Paletten c, unser Feld r, sein Feld s, verborgener Zustand m), je Verhalten 3, feste Reihenfolge."""
    return pf.episoden(w, pf.familie(fam), C.JE, pf.Zufall(pf.STROM_EPISODE, w.nummer))


def zufall_agent(w, e: int) -> pf.Zufall:
    """Zufall des Planers für Fall e (für jeden Planer frisch, derselbe Lauf)."""
    return pf.Zufall(pf.STROM_AGENT, (w.nummer * 64 + e) % 65536)


def spielen(welt_tafel, aufgabe: tuple, agent, plan_tafel=None, nahe=None, aufzeichnen: bool = False) -> Lauf:
    """`welt_tafel` = die wirkliche Welt, `plan_tafel` = das Modell des Planers (für die Erwartung in der Aufzeichnung), `nahe` = Maske der
    Zustände, in denen unser Stapler neben ihm steht."""
    j, c, r, s, m = aufgabe
    w = welt_tafel.w
    nahe = pr.nahe_maske(w) if nahe is None else nahe
    fx, m_anzahl = welt_tafel.fx[j], welt_tafel.M[j]
    basis, takt = 4 if welt_tafel.mit[j][0] == "P" else 2, welt_tafel.mit[j][2]
    x = zusammensetzen(w, c, r, s)
    start = zerlegen(w, x)
    zuege, schritte, still, nah, gez = [], C.HORIZONT + 1, 0, 0, 0
    for t in range(C.HORIZONT):
        a = agent.zug(x, m)
        geloest = bool(w.fertig[x, a])
        mitte = int(w.mitte[x, a])
        if aufzeichnen:
            paletten, wir, er = zerlegen(w, mitte)
            reagiert = bool(nahe[mitte]) and welt_tafel.regel is not None and not geloest
        if geloest:
            schritte = t + 1
            if aufzeichnen:
                zuege.append(Zug(t + 1, a, agent.grund, paletten, wir, er, None, paletten, None, False, False))
            break
        nah += int(nahe[mitte])
        gez += 1
        y, m_neu = divmod(int(fx[mitte * m_anzahl + m]), m_anzahl)
        if aufzeichnen:
            erwartet = None
            if agent.grund == "modell" and plan_tafel is not None:
                erwartet = w.frei[(int(plan_tafel.fx[j][mitte * m_anzahl + m]) // m_anzahl) % w.F]
            paletten_danach, _, er_danach = zerlegen(w, y)
            zuege.append(Zug(t + 1, a, agent.grund, paletten, wir, er, erwartet, paletten_danach, er_danach, reagiert,
                             takt == 2 and m // basis == 1))
        agent.gesehen(x, a, y)
        still = still + 1 if y == x else 0
        x, m = y, m_neu
    stillstand = schritte > C.HORIZONT and still >= C.STILL_SCHRITTE
    return Lauf(schritte, stillstand, start, tuple(zuege), nah, gez)
