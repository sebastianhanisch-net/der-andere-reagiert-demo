"""Der Messlauf je Lager und Familie. `tools/dar_messen.py` ruft das und schreibt `dar_zahlen.json`; die Tests rechnen einzelne Lager damit nach.

Die Läufe heißen
  "bekannt|<Welt>|<Annahme>"      Welt und Annahme aus keine, warten, ausweichen (Experiment 3; die Diagonale und die Zeile „Annahme keine“
                                  sind zugleich „mit“ und „ohne“ bei bekannter Regel)
  "liste|<Welt>|mit" / "…|ohne"   nur die Familie bekannt, Welt warten oder ausweichen
"""

import pn_fremd as pf
import pn_reaktion as pr

import dar_constants as C
import dar_lauf as L
import dar_planer as P

BEKANNT = tuple(f"bekannt|{w}|{a}" for w in C.WELTEN for a in C.WELTEN)
LISTE = tuple(f"liste|{w}|{m}" for w in C.REAKTIONEN for m in C.PLANER)
LAEUFE = BEKANNT + LISTE
# Läufe, deren Zufallszug-Anteil gewählt wird (bei bekannter Regel und richtiger Annahme zieht der Planer nie zufällig: Anteil 0)
ABZUSTIMMEN = tuple(n for n in BEKANNT if n.split("|")[1] != n.split("|")[2]) + LISTE


def eingefrorene_eps(fam: str) -> dict:
    """{Laufname: Anteil} aus `dar_constants`."""
    eps = {}
    for name in LAEUFE:
        art, welt, rest = name.split("|")
        if art == "bekannt":
            eps[name] = C.EPS_FALSCH[fam][welt][rest]
        else:
            eps[name] = (C.EPS_LISTE_MIT if rest == "mit" else C.EPS_LISTE_OHNE)[fam][welt]
    return eps


class Lagerlauf:
    """Alle Tafeln eines Lagers und einer Familie (drei Welten: ohne Reaktion, wartet, weicht aus)."""

    def __init__(self, nummer: int, fam: str):
        self.w = pf.Welt(nummer)
        self.fam = fam
        self.kontext = P.Kontext(self.w)
        self.tafeln = {"keine": P.Tafeln(self.w, fam)}
        for regel in C.REAKTIONEN:
            self.tafeln[regel] = P.Tafeln(self.w, fam, regel)
        self.nahe = pr.nahe_maske(self.w)
        self.aufgaben = L.aufgaben(self.w, fam)

    def spiele(self, name: str, e: int, eps: float):
        art, welt, rest = name.split("|")
        aufgabe = self.aufgaben[e]
        zf = L.zufall_agent(self.w, e)
        welt_tafel = self.tafeln[welt]
        if art == "bekannt":
            agent = P.Bekannt(self.kontext, self.tafeln[rest], aufgabe[0], zf, eps)
        else:
            agent = P.Liste(self.kontext, self.tafeln[welt if rest == "mit" else "keine"], zf, eps)
        return L.spielen(welt_tafel, aufgabe, agent, nahe=self.nahe)


def abstimme_lager(nummer: int, fam: str) -> dict:
    """{Laufname: {Anteil: [36 Schrittzahlen]}} für ein Abstimmlager."""
    lauf = Lagerlauf(nummer, fam)
    return {name: {eps: [lauf.spiele(name, e, eps).schritte for e in range(C.FAELLE)] for eps in C.EPS_RASTER} for name in ABZUSTIMMEN}


def messe_lager(nummer: int, fam: str, eps: dict) -> dict:
    """Rohdaten eines Testlagers: `schritte` je Lauf; für „bekannt“ mit richtiger Annahme und „ohne“ in den reagierenden Welten auch `still` und
    (nur richtige Annahme) `nahe` und `gezaehlt`."""
    lauf = Lagerlauf(nummer, fam)
    erg = {"schritte": {}, "still": {}, "nahe": {}, "gezaehlt": {}}
    for name in LAEUFE:
        ergebnisse = [lauf.spiele(name, e, eps[name]) for e in range(C.FAELLE)]
        erg["schritte"][name] = [x.schritte for x in ergebnisse]
        art, welt, rest = name.split("|")
        if art == "bekannt" and welt != "keine" and rest in (welt, "keine"):
            erg["still"][name] = sum(x.still for x in ergebnisse)
        if art == "bekannt" and welt != "keine" and rest == welt:
            erg["nahe"][welt] = sum(x.nahe for x in ergebnisse)
            erg["gezaehlt"][welt] = sum(x.gezaehlt for x in ergebnisse)
    return erg
