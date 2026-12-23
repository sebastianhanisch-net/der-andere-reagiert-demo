"""Zweiter Rechenweg für die Orakel-Tests: dieselben Regeln, neu und einzeln geschrieben (Felder als Zeile und Spalte, Paletten als Menge, keine
Tabellen, keine Arrays), Planer als Vorwärtssuchen. Vom kopierten Kern kommen nur das Lager selbst (Regale, Stellplätze, Stationen) und der
Zufallsgenerator."""

from fractions import Fraction

import pm_rng
import pn_fremd as pf

SCHRITT = ((-1, 0), (1, 0), (0, -1), (0, 1))          # oben, unten, links, rechts
WARTEN = 4
UHRZEIGER = {0: 3, 3: 1, 1: 2, 2: 0}                  # Rechtsdrehung: oben -> rechts -> unten -> links
GEGEN_UHR = {0: 2, 2: 1, 1: 3, 3: 0}                  # Linksdrehung
KEHRT = {0: 1, 1: 0, 2: 3, 3: 2}
KAPPE = 100


def punkt(w, f):
    return divmod(f, w.lager.w)


class Lager:
    """Das Lager als Menge befahrbarer Punkte."""

    def __init__(self, w):
        self.h, self.b = w.lager.h, w.lager.w
        self.regale = {divmod(f, self.b) for f in w.lager.regale}
        self.ziele = frozenset(divmod(f, self.b) for f in w.lager.ziele)
        self.stationen = [punkt(w, w.frei[i]) for i in w.stationen]
        self._allein = {}

    def neben(self, p, a):
        q = (p[0] + SCHRITT[a][0], p[1] + SCHRITT[a][1])
        return q if 0 <= q[0] < self.h and 0 <= q[1] < self.b and q not in self.regale else None


def nahe(L, wir, er):
    return any(L.neben(er, a) == wir for a in range(4))


def unser_zug(L, paletten, wir, er, a):
    """(Paletten, unser Feld) nach unserem Zug; `er` = None, wenn er nicht da ist."""
    if a == WARTEN:
        return paletten, wir
    t = L.neben(wir, a)
    if t is None or t == er:
        return paletten, wir
    if t not in paletten:
        return paletten, t
    u = L.neben(t, a)
    if u is None or u == er or u in paletten:
        return paletten, wir
    return (paletten - {t}) | {u}, t


def fahrt(L, paletten, wir, er, a, schiebend):
    """Sein Fahrversuch: (Paletten, sein Feld) oder None."""
    t = L.neben(er, a)
    if t is None or t == wir:
        return None
    if t not in paletten:
        return paletten, t
    u = L.neben(t, a)
    if not schiebend or u is None or u == wir or u in paletten:
        return None
    return (paletten - {t}) | {u}, t


def weg_zum(L, ziel, sperre):
    """Schritte zum Ziel je erreichbarem Feld (leer, wenn das Ziel gesperrt ist)."""
    abstand = {} if ziel in sperre else {ziel: 0}
    rand = list(abstand)
    while rand:
        neu = []
        for p in rand:
            for a in range(4):
                q = L.neben(p, a)
                if q is not None and q not in abstand and q not in sperre:
                    abstand[q] = abstand[p] + 1
                    neu.append(q)
        rand = neu
    return abstand


def er_zug(L, verhalten, paletten, wir, er, m):
    """Sein Schritt nach seiner Regel: (Paletten, sein Feld, neuer verborgener Zustand)."""
    fam, regel, takt, schiebend = verhalten
    basis = 4 if fam == "P" else 2
    richtung, phase = m % basis, m // basis
    if takt == 2 and phase == 1:
        return paletten, er, richtung
    plus = basis if takt == 2 else 0
    if fam == "P":
        erg = fahrt(L, paletten, wir, er, richtung, schiebend)
        if erg is None:
            richtung = {"rechts": UHRZEIGER, "links": GEGEN_UHR, "kehrt": KEHRT}[regel][richtung]
            erg = fahrt(L, paletten, wir, er, richtung, schiebend)
        erg = erg or (paletten, er)
        return erg[0], erg[1], richtung + plus
    auftrag = richtung
    stationen = [L.stationen[regel[0]], L.stationen[regel[1]]]
    if er == stationen[auftrag]:
        auftrag = 1 - auftrag
    abstand = weg_zum(L, stationen[auftrag], set() if schiebend else set(paletten))
    wahl = None
    if er in abstand:
        for a in range(4):
            q = L.neben(er, a)
            if q is not None and abstand.get(q) == abstand[er] - 1:
                wahl = a
                break
    if wahl is None:
        if er != stationen[auftrag]:
            auftrag = 1 - auftrag
        return paletten, er, auftrag + plus
    erg = fahrt(L, paletten, wir, er, wahl, schiebend) or (paletten, er)
    return erg[0], erg[1], auftrag + plus


def welt_schritt(L, verhalten, paletten, wir, er, m, reaktion):
    """Sein Schritt in der wirklichen (oder angenommenen) Welt mit Reaktion `reaktion` (None, „warten“, „ausweichen“)."""
    if reaktion is None or not nahe(L, wir, er):
        return er_zug(L, verhalten, paletten, wir, er, m)
    if reaktion == "warten":
        return paletten, er, m
    fam, _, takt, _ = verhalten
    basis = 4 if fam == "P" else 2
    richtung, phase = m % basis, m // basis
    von_uns = next(a for a in range(4) if L.neben(er, a) == wir)
    ziel, wohin = er, None
    for a in (KEHRT[von_uns], 0, 1, 2, 3):
        t = L.neben(er, a)
        if t is not None and t != wir and t not in paletten:
            ziel, wohin = t, a
            break
    if wohin is not None and fam == "P":
        richtung = wohin
    plus = basis * (1 - phase) if takt == 2 else 0
    return paletten, ziel, richtung + plus


# ------------------------------------------------------------ Vorwärtssuchen

def _breite(start, schritt, aktionen, grenze=10_000):
    """Schritte bis gelöst per Breitensuche vorwärts (None = unlösbar). `schritt(z, a)` -> (Folgezustand, gelöst)."""
    rand, gesehen = [start], {start}
    for n in range(1, grenze + 1):
        neu = []
        for z in rand:
            for a in range(aktionen):
                z2, fertig = schritt(z, a)
                if fertig:
                    return n
                if z2 not in gesehen:
                    gesehen.add(z2)
                    neu.append(z2)
        if not neu:
            return None
        rand = neu
    return None


def schritte_allein(L, paletten, wir):
    """Schritte bis gelöst ohne den anderen (0 = schon gelöst, None = unlösbar)."""
    if paletten == L.ziele:
        return 0
    schluessel = (paletten, wir)
    if schluessel not in L._allein:
        def schritt(z, a):
            p, r = unser_zug(L, z[0], z[1], None, a)
            return (p, r), p == L.ziele
        L._allein[schluessel] = _breite(schluessel, schritt, 4)
    return L._allein[schluessel]


def werte_modell(L, verhalten, paletten, wir, er, m, reaktion):
    """Je Zug: Schritte bis gelöst im Modell (1 = sofort, None = laut Modell unlösbar). Gemerkt werden die Ergebnisse je Lage, dazu bei einer
    erfolglosen Suche alle dabei besuchten Lagen (auch sie sind unlösbar)."""
    merk = L.__dict__.setdefault("_modell", {}).setdefault((verhalten, reaktion), {})

    def schritt(z, a):
        p, r = unser_zug(L, z[0], z[1], z[2], a)
        if p == L.ziele:
            return z, True
        p2, s2, m2 = welt_schritt(L, verhalten, p, r, z[2], z[3], reaktion)
        return (p2, r, s2, m2), False

    def abstand(start):
        if start in merk:
            return merk[start]
        rand, gesehen, n = [start], {start}, 0
        while rand:
            n += 1
            neu = []
            for z in rand:
                for a in range(5):
                    z2, fertig = schritt(z, a)
                    if fertig:
                        merk[start] = n
                        return n
                    if z2 not in gesehen and merk.get(z2, 0) is not None:          # bekannt unlösbare Lagen nicht erneut absuchen
                        gesehen.add(z2)
                        neu.append(z2)
            rand = neu
        for z in gesehen:
            merk[z] = None
        return None

    werte = []
    for a in range(5):
        z2, fertig = schritt((paletten, wir, er, m), a)
        if fertig:
            werte.append(1)
        else:
            d = abstand(z2)
            werte.append(None if d is None else 1 + d)
    return werte


def _erster_kleinster(werte):
    endlich = [w for w in werte if w is not None]
    return werte.index(min(endlich)) if endlich else None


# ------------------------------------------------------------ Planer

class Rueckfall:
    """Gemeinsame Festlegungen: Zufallszug bei wiederholter Lage, sonst bei Sackgasse „er steht“, dann ohne ihn, dann beliebig."""

    def __init__(self, L, eps, lauf):
        self.L, self.eps, self.lauf, self.zaehler = L, eps, lauf, 0
        self.lagen = set()

    def u(self):
        wert = float(pm_rng.uniform(pf.SEED, pf.STROM_AGENT, self.lauf, self.zaehler))
        self.zaehler += 1
        return wert

    def ohne_ihn(self, paletten, wir):
        werte = []
        for a in range(4):
            p, r = unser_zug(self.L, paletten, wir, None, a)
            if p == self.L.ziele:
                werte.append(1)
            else:
                d = schritte_allein(self.L, p, r)
                werte.append(None if d is None or d == 0 else 1 + d)
        return werte

    def schleife(self, paletten, wir, er):
        lage = (paletten, wir, er)
        war = lage in self.lagen
        self.lagen.add(lage)
        return war and self.eps > 0 and self.u() < self.eps

    def zufall(self, paletten, wir):
        ohne = self.ohne_ihn(paletten, wir)
        gut = [a for a in range(4) if ohne[a] is not None]
        if schritte_allein(self.L, paletten, wir) is not None:
            gut.append(WARTEN)
        return gut[int(self.u() * len(gut))] if gut else int(self.u() * 5)

    def stehend(self, paletten, wir, er):
        L = self.L

        def schritt(z, a):
            p, r = unser_zug(L, z[0], z[1], er, a)
            return (p, r), p == L.ziele

        werte = []
        for a in range(5):
            z2, fertig = schritt((paletten, wir), a)
            d = 0 if fertig else _breite(z2, schritt, 5)
            werte.append(1 if fertig else None if d is None else 1 + d)
        a = _erster_kleinster(werte)
        if a is not None:
            return a
        a = _erster_kleinster(self.ohne_ihn(paletten, wir))
        return a if a is not None else int(self.u() * 5)


class Bekannt(Rueckfall):
    def __init__(self, L, verhalten, reaktion, eps, lauf):
        super().__init__(L, eps, lauf)
        self.verhalten, self.reaktion = verhalten, reaktion

    def zug(self, paletten, wir, er, m):
        if self.schleife(paletten, wir, er):
            return self.zufall(paletten, wir)
        a = _erster_kleinster(werte_modell(self.L, self.verhalten, paletten, wir, er, m, self.reaktion))
        return a if a is not None else self.stehend(paletten, wir, er)


class Liste(Rueckfall):
    """Gewichte als Brüche je (Verhalten, verborgener Zustand); alle Verhalten gleich, darin jeder Zustand gleich."""

    def __init__(self, L, verhalten_liste, reaktion, eps, lauf):
        super().__init__(L, eps, lauf)
        self.liste, self.reaktion = verhalten_liste, reaktion
        self.anfang = {}
        for j, v in enumerate(verhalten_liste):
            anzahl = (4 if v[0] == "P" else 2) * v[2]
            for m in range(anzahl):
                self.anfang[(j, m)] = Fraction(1, len(verhalten_liste) * anzahl)
        self.gewicht = dict(self.anfang)

    def zug(self, paletten, wir, er):
        if self.schleife(paletten, wir, er):
            return self.zufall(paletten, wir)
        summe = [Fraction(0)] * 5
        for (j, m), g in self.gewicht.items():
            werte = werte_modell(self.L, self.liste[j], paletten, wir, er, m, self.reaktion)
            for a, w in enumerate(werte):
                summe[a] += g * (KAPPE if w is None else min(w, KAPPE))
        if min(summe) >= KAPPE:
            return self.stehend(paletten, wir, er)
        return summe.index(min(summe))

    def beobachtet(self, paletten, wir, er, a, lage_neu):
        neu = {}
        for (j, m), g in self.gewicht.items():
            p, r = unser_zug(self.L, paletten, wir, er, a)
            p2, s2, m2 = welt_schritt(self.L, self.liste[j], p, r, er, m, self.reaktion)
            if (p2, r, s2) == lage_neu:
                neu[(j, m2)] = neu.get((j, m2), Fraction(0)) + g
        gesamt = sum(neu.values())
        self.gewicht = {k: g / gesamt for k, g in neu.items()} if neu else dict(self.anfang)


def spiele(L, verhalten, reaktion, paletten, wir, er, m, agent, horizont=30):
    """Die wirkliche Welt hat die Reaktion `reaktion`. Rückgabe: (Schritte oder horizont + 1, Zugfolge)."""
    zuege = []
    for t in range(horizont):
        a = agent.zug(paletten, wir, er, m) if isinstance(agent, Bekannt) else agent.zug(paletten, wir, er)
        zuege.append(a)
        p, r = unser_zug(L, paletten, wir, er, a)
        if p == L.ziele:
            return t + 1, zuege
        p2, s2, m = welt_schritt(L, verhalten, p, r, er, m, reaktion)
        if isinstance(agent, Liste):
            agent.beobachtet(paletten, wir, er, a, (p2, r, s2))
        paletten, wir, er = p2, r, s2
    return horizont + 1, zuege


def aufgabe_lesen(w, aufgabe):
    """(Paletten, unser Feld, sein Feld, m) als Punkte aus der Aufgabe (j, c, r, s, m) des Kerns."""
    _, c, r, s, m = aufgabe
    return frozenset(punkt(w, w.frei[i]) for i in w.komb[c]), punkt(w, w.frei[r]), punkt(w, w.frei[s]), m
