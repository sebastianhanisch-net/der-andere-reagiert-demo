"""Die beiden Planer (übernommen aus der Vormessung `v04_mess.py`): „bekannt“ kennt Verhalten und verborgenen Zustand, „Liste“ kennt nur die Familie und
mittelt die Kosten über alle noch möglichen Hypothesen. Ob ein Planer die Reaktion mitrechnet, liegt allein an der Tafel, die er bekommt.

`grund` hält fest, wie der letzte Zug zustande kam: „modell“, „zufall“ (Lage wiederholt) oder „sackgasse“ (laut Modell kein Weg mehr: er plant dann,
als stünde der andere still). Das ändert am Verhalten nichts."""

import numpy as np

import pn_agenten as pa
import pn_fremd as pf
import pn_reaktion as pr

import dar_constants as C
import dar_suche as S


class Kontext:
    """Was die Rückfälle aus `pn_agenten.Ersatz` brauchen: die Welt und das Modell „er steht“."""

    obs = pa.LagerKontext.obs

    def __init__(self, welt):
        self.w = welt
        self.steht = S.modell(welt, *S.uebergang(welt, ("steht",)))


class Tafeln:
    """Modelle der Verhaltensweisen eines Lagers für eine Welt (regel = None: ohne Reaktion). `nummern` = nur diese bauen (sonst alle zwölf)."""

    def __init__(self, welt, fam: str, regel=None, nummern=None, ohne=None):
        """`ohne`: schon gebaute Tafeln ohne Reaktion, deren Übergänge wiederverwendet werden (nur Rechenzeit)."""
        self.w, self.regel = welt, regel
        self.mit = pf.familie(fam)
        self.fx, self.M, self.nach, self.d = {}, {}, {}, {}
        for j in range(len(self.mit)) if nummern is None else nummern:
            if ohne is not None and regel:
                fx, m_anzahl = pr.reagiere(welt, self.mit[j], ohne.fx[j], ohne.M[j], regel), ohne.M[j]
            else:
                fx, m_anzahl = S.uebergang(welt, self.mit[j], regel)
            nach, _, d, _ = S.modell(welt, fx, m_anzahl)
            self.fx[j], self.M[j], self.nach[j], self.d[j] = fx, m_anzahl, nach, d

    def kosten(self, j: int, x: int, ms):
        """[len(ms), 5]: Schritte bis gelöst je Hypothese (Verhalten j, verborgene Zustände ms) und Zug, KAPPE = laut Modell unlösbar."""
        anzahl = self.M[j]
        gross = x * anzahl + ms
        dd = self.d[j][self.nach[j][gross]].astype(np.float64)
        k = np.where(dd > 0, np.minimum(dd + 1.0, C.KAPPE), C.KAPPE)
        return np.where(self.w.fertig[x][None, :], 1.0, k)


class Bekannt(pa.Ersatz):
    """Kennt Verhalten j und den verborgenen Zustand; wählt nach jedem Schritt neu den ersten kürzesten Zug seiner Tafel."""

    def __init__(self, kontext, tafel: Tafeln, j: int, zf, eps: float):
        super().__init__(kontext, zf, eps)
        self.t, self.j = tafel, j
        self.grund = None

    def zug(self, x, m_wahr):
        if self.schleife(x):
            self.grund = "zufall"
            return self.zufall(x)
        q = self.t.kosten(self.j, x, np.array([m_wahr]))[0]
        if q.min() >= C.KAPPE:
            self.grund = "sackgasse"
            return self.stehend(x)
        self.grund = "modell"
        return pa.waehle(list(q), self.zf, False)

    def gesehen(self, x, a, y):
        pass


class Liste(pa.Ersatz):
    """Kennt nur die Familie: gleiche Anfangsgewichte für alle Verhalten, streicht nach jeder Beobachtung und mittelt die Kosten (Gewichte).
    Passt keine Hypothese mehr zu einer Beobachtung (weil ihr Modell die Reaktion nicht kennt), beginnt er von vorn."""

    def __init__(self, kontext, tafel: Tafeln, zf, eps: float):
        super().__init__(kontext, zf, eps)
        self.t = tafel
        n = len(tafel.mit)
        self.anfang = [(j, np.arange(tafel.M[j]), np.full(tafel.M[j], 1.0 / (n * tafel.M[j]))) for j in range(n)]
        self.hyp = self.anfang
        self.grund = None

    def zug(self, x, m_wahr):
        if self.schleife(x):
            self.grund = "zufall"
            return self.zufall(x)
        summe = np.zeros(pf.AKTIONEN)
        for j, ms, g in self.hyp:
            summe += g @ self.t.kosten(j, x, ms)
        if summe.min() >= C.KAPPE * (1 - 1e-9):
            self.grund = "sackgasse"
            return self.stehend(x)
        self.grund = "modell"
        return pa.waehle(list(np.round(summe, 6)), self.zf, False)

    def gesehen(self, x, a, y):
        neu = []
        for j, ms, g in self.hyp:
            anzahl = self.t.M[j]
            ziel = self.t.nach[j][x * anzahl + ms, a]
            passt = (ziel // anzahl) == y
            if passt.any():
                s = np.bincount(ziel[passt] % anzahl, weights=g[passt], minlength=anzahl)
                bleibt = np.flatnonzero(s > 0)
                neu.append((j, bleibt, s[bleibt]))
        gesamt = sum(g.sum() for _, _, g in neu)
        self.hyp = [(j, ms, g / gesamt) for j, ms, g in neu] if neu else self.anfang
