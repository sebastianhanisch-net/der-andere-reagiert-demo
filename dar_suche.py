"""Schnellere Fassungen von `pn_fremd.suche_rueckwaerts` und `pn_fremd.Welt.modell`, dazu das Modell mit Reaktion. Gleiches Ergebnis wie im Kern
(geprüft in tests/test_oracle_*.py). Der kopierte Kern bleibt unverändert; dieses Modul ersetzt nichts darin."""

import numpy as np

import pn_fremd as pf
import pn_reaktion as pr


def suche_rueckwaerts(nach, fertig, gueltig):
    """Abstand (Schritte bis gelöst) bei deterministischem Übergang; -1 = unlösbar oder ungültig. `nach` [N, A], `fertig` [N, A], `gueltig` [N].

    Von den Zuständen mit einem lösenden Zug aus wird rückwärts über die Vorgängerliste gesucht."""
    anzahl, aktionen = nach.shape
    ziel = nach.ravel()
    zeiger = np.zeros(anzahl + 1, dtype=np.int64)
    np.cumsum(np.bincount(ziel, minlength=anzahl), out=zeiger[1:])
    # Vorgängerliste: Folgezustand in die oberen, Stelle in die unteren 32 Bit und die Zahlen sortieren (viel schneller als argsort)
    schluessel = (ziel.astype(np.int64) << 32) | np.arange(ziel.size, dtype=np.int64)
    schluessel.sort()
    vorgaenger = ((schluessel & 0xFFFFFFFF) // aktionen).astype(np.int32)
    del schluessel
    d = np.full(anzahl, -1, dtype=np.int16)
    front = np.flatnonzero(gueltig & fertig.any(axis=1))
    d[front] = 1
    frei = gueltig & (d < 0)
    maske = np.zeros(anzahl, dtype=bool)
    stufe = 1
    while front.size:
        stufe += 1
        anfang = zeiger[front]
        laenge = zeiger[front + 1] - anfang
        summe = int(laenge.sum())
        if not summe:
            break
        stellen = np.repeat(anfang - np.concatenate([[0], np.cumsum(laenge)[:-1]]), laenge) + np.arange(summe)
        neu = vorgaenger[stellen]
        neu = neu[frei[neu]]
        maske[neu] = True
        front = np.flatnonzero(maske)
        maske[front] = False
        frei[front] = False
        d[front] = stufe
    return d


def uebergang(welt, mitglied, regel=None):
    """(fx, M) wie `pn_fremd.Welt.fremd`; mit `regel` („warten“ oder „ausweichen“) reagiert er, wenn unser Stapler nach unserem Zug neben ihm steht."""
    fx, m_anzahl = welt.fremd(mitglied)
    if regel:
        fx = pr.reagiere(welt, mitglied, fx, m_anzahl, regel)
    return fx, m_anzahl


def modell(welt, fx, m_anzahl):
    """(nach [N, 5], fertig [N, 5], abstand [N], M) wie `pn_fremd.Welt.modell`, die Nachfolgertabelle aber in einem Zugriff statt spaltenweise."""
    n = len(welt.gc)
    nach = fx.reshape(n, m_anzahl)[welt.mitte].transpose(0, 2, 1).reshape(n * m_anzahl, pf.AKTIONEN).astype(np.int32)
    fertig = np.repeat(welt.fertig, m_anzahl, axis=0)
    gueltig = np.repeat(welt.gueltig, m_anzahl)
    return nach, fertig, suche_rueckwaerts(nach, fertig, gueltig), m_anzahl
