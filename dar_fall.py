"""Ein Fall für das Experiment „Ein Lauf“, live gerechnet: die erste der drei Testfälle eines Verhaltens in einem Lager, einmal mit und einmal ohne die
Reaktion im Modell, bei bekannter Regel. Gebaut werden nur die Tafeln dieses einen Verhaltens."""

from functools import lru_cache

import pn_fremd as pf

import dar_constants as C
import dar_lauf as L
import dar_planer as P
import dar_visualization as V

_DREHUNG = {"rechts": "dreht rechts", "links": "dreht links", "kehrt": "kehrt um"}


def verhalten_name(fam: str, j: int) -> str:
    """Lesbarer Name, z. B. „P1: Patrouille, dreht rechts, jeden Schritt, schiebt nicht“."""
    mit = pf.familie(fam)[j]
    takt = "jeden Schritt" if mit[2] == 1 else "jeden zweiten Schritt"
    schiebt = "schiebt Paletten" if mit[3] else "schiebt nicht"
    if fam == "P":
        art = f"Patrouille, {_DREHUNG[mit[1]]}"
    else:
        art = f"Aufträge zwischen Station {mit[1][0] + 1} und {mit[1][1] + 1}"
    return f"{fam}{j + 1}: {art}, {takt}, {schiebt}"


@lru_cache(maxsize=4)
def _lager(lager: int) -> tuple:
    """Lager und Modell „er steht“, je Lager nur einmal gebaut."""
    w = pf.Welt(lager)
    return w, P.Kontext(w)


def ein_fall(lager: int, fam: str, j: int, regel: str) -> tuple:
    """(Karte für die Abbildung, {"mit": Lauf, "ohne": Lauf}) mit Aufzeichnung."""
    w, kontext = _lager(lager)
    ohne_tafel = P.Tafeln(w, fam, None, [j])
    welt_tafel = P.Tafeln(w, fam, regel, [j], ohne=ohne_tafel)
    e = j * C.JE
    aufgabe = L.aufgaben(w, fam)[e]
    laeufe = {}
    for art, tafel, eps in (("mit", welt_tafel, 0.0), ("ohne", ohne_tafel, C.EPS_OHNE[fam][regel])):
        agent = P.Bekannt(kontext, tafel, j, L.zufall_agent(w, e), eps)
        laeufe[art] = L.spielen(welt_tafel, aufgabe, agent, plan_tafel=tafel, aufzeichnen=True)
    stationen = [i + 1 for i in pf.familie(fam)[j][1]] if fam == "A" else []
    return V.karte_von(w, stationen), laeufe
