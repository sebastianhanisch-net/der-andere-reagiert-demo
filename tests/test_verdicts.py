"""Verdikte und die Regel „Was nehme ich wann?“ an von Hand gesetzten Werten: jede Schwelle von beiden Seiten, jede Zahl im Text."""

import pytest

import dar_evaluation as E


def d(wert, se=1.0):
    return {"wert": wert, "se": se}


# ------------------------------------------------------------ Experiment 1

def test_lauf_alle_vier_saetze():
    assert E.verdict_lauf(3, 5) == ("success", "Mitrechnen spart in diesem Lauf 2 Schritte.")
    assert E.verdict_lauf(4, 5) == ("success", "Mitrechnen spart in diesem Lauf 1 Schritt.")
    assert E.verdict_lauf(7, 7) == ("info", "Beide Planer brauchen gleich viele Schritte, hier reicht der Planer ohne Reaktion.")
    assert E.verdict_lauf(12, 31) == ("success", "Ohne Reaktion im Modell wird die Aufgabe nicht in 30 Schritten gelöst, mit ihr in 12 Schritten.")
    assert E.verdict_lauf(31, 31) == ("warning", "Auch mit Reaktion im Modell wird die Aufgabe nicht in 30 Schritten gelöst. Das liegt nicht am "
                                      "Modell: Mit richtiger Reaktion findet dieser Planer den kürzesten Weg.")


def test_lauf_grenze_30_zaehlt_als_geloest():
    assert E.verdict_lauf(30, 30)[1].startswith("Beide")
    assert E.verdict_lauf(30, 31)[1].endswith("mit ihr in 30 Schritten.")


def test_lauf_ohne_kuerzer_kann_nicht_vorkommen():
    with pytest.raises(ValueError):
        E.verdict_lauf(6, 5)


# ------------------------------------------------------------ Experiment 2

def test_viele_schwelle_zwei_standardfehler():
    gleich = {"diff": d(2.0, 1.0), "ohne": {"wert": 40.0}}
    assert E.verdict_viele(gleich) == ("info", "Der Unterschied ist kleiner als die Unsicherheit.")
    mehr = {"diff": d(2.01, 1.0), "ohne": {"wert": 40.0}}
    assert E.verdict_viele(mehr) == ("success", "Mitrechnen löst 2,0 Punkte mehr.")


def test_viele_satz_zum_einfachen_weg_ab_fuenfzig_prozent():
    z = {"diff": d(9.4, 1.0), "ohne": {"wert": 50.0}}
    assert E.verdict_viele(z)[1] == "Mitrechnen löst 9,4 Punkte mehr. Schon ohne Reaktion werden 50,0 % gelöst: oft reicht der einfache Weg."
    z["ohne"]["wert"] = 49.9
    assert E.verdict_viele(z)[1] == "Mitrechnen löst 9,4 Punkte mehr."


def test_satz_liste_gesichert_und_nicht():
    z = {"mit": {"wert": 84.4}, "ohne": {"wert": 76.5}, "diff": d(8.0, 1.0)}
    assert E.satz_liste(z).endswith("löst er mit Reaktion im Modell 84,4 % und ohne sie 76,5 % der Aufgaben. Der Unterschied von +8,0 ± 1,0 "
                                    "Punkten ist gesichert.")
    z["diff"] = d(2.0, 1.0)
    assert E.satz_liste(z).endswith("ist nicht gesichert.")


# ------------------------------------------------------------ Experiment 3

def zelle(wert, verlust, gegen_keine, se=1.0):
    return {"wert": wert, "minus_richtig": d(-verlust, se), "minus_keine": d(gegen_keine, se)}


def test_zelle_arten_an_beiden_seiten():
    assert E.zelle_art("warten", "warten", zelle(90, 0, 10)) == "richtig"
    assert E.zelle_art("warten", "ausweichen", zelle(88, 2.0, -5)) == "kostet_nichts"           # genau zwei Standardfehler: nicht gesichert
    assert E.zelle_art("warten", "ausweichen", zelle(88, 2.01, -2.01)) == "schlechter"
    assert E.zelle_art("warten", "ausweichen", zelle(88, 2.01, -2.0)) == "wie_keine"
    assert E.zelle_art("warten", "ausweichen", zelle(88, 2.01, 2.0)) == "wie_keine"
    assert E.zelle_art("warten", "ausweichen", zelle(88, 2.01, 2.01)) == "besser"
    assert E.zelle_art("warten", "keine", zelle(80, 9.4, 0)) == "kostet"
    assert E.zelle_art("warten", "keine", zelle(89, 1.0, 0)) == "kostet_nichts"


def test_verdikt_falsch_richtig_am_besten_und_schlechter():
    zeile = {"keine": zelle(79.7, 9.4, 0), "warten": zelle(89.2, 0, 9.4), "ausweichen": zelle(73.6, 15.6, -6.1)}
    kind, text = E.verdict_falsch("warten", zeile)
    assert kind == "warning"
    assert text == ("Wenn er wartet, ist die richtige Annahme am besten. Gar keine Reaktion anzunehmen kostet 9,4 Punkte. Die falsche Annahme „weicht aus“ "
                    "ist schlechter als gar keine (15,6 Punkte unter der richtigen).")


def test_verdikt_falsch_trotzdem_besser_und_kostet_nichts():
    zeile = {"keine": zelle(88.0, 8.5, 0), "warten": zelle(91.2, 5.3, 3.2), "ausweichen": zelle(96.5, 0, 8.5)}
    assert E.verdict_falsch("ausweichen", zeile) == (
        "info", "Wenn er ausweicht, ist die richtige Annahme am besten. Gar keine Reaktion anzunehmen kostet 8,5 Punkte. Die falsche Annahme „wartet“ "
                "ist hier trotzdem besser als gar keine (5,3 Punkte unter der richtigen).")
    zeile["warten"] = zelle(96.0, 0.5, 8.0)
    kind, text = E.verdict_falsch("ausweichen", zeile)
    assert "Die falsche Annahme „wartet“ kostet hier nichts." in text and "am besten" not in text
    zeile["keine"] = zelle(96.0, 0.5, 0)
    assert "Gar keine Reaktion anzunehmen kostet hier nichts." in E.verdict_falsch("ausweichen", zeile)[1]


def test_verdikt_falsch_wie_keine():
    zeile = {"keine": zelle(80.0, 9.0, 0), "warten": zelle(89.0, 0, 9.0), "ausweichen": zelle(81.0, 8.0, 1.0)}
    assert "nicht messbar anders als gar keine (8,0 Punkte unter der richtigen)." in E.verdict_falsch("warten", zeile)[1]


def test_gegenfall_und_hilft():
    zeile = {"keine": zelle(92.5, 0, 0), "warten": zelle(89.5, 3.0, -3.0), "ausweichen": zelle(92.0, 0.5, -0.5)}
    assert E.satz_gegenfall(zeile) == ("**Gegenfall:** Reagiert er nicht, gibt es nichts mitzurechnen; „wartet“ zu unterstellen kostet 3,0 Punkte, "
                                       "„weicht aus“ zu unterstellen kostet nichts Messbares.")
    fam = {"ausweichen": {"ausweichen": {"wert": 96.5}}, "keine": {"keine": {"wert": 92.5}}}
    assert "(96,5 % gegen 92,5 %, gepaart +4,0 ± 1,0 Punkte)" in E.satz_hilft(fam, d(4.0, 1.0))
    assert E.satz_hilft(fam, d(2.0, 1.0)) == ""


def test_zahlen_mit_komma_und_minuszeichen():
    assert E.zahl(-0.04) == "0,0" and E.zahl(-1.25, 2) == "−1,25" and E.pm(d(0.0, 0.5)) == "0,0 ± 0,5" and E.pm(d(-2.6, 2.1)) == "−2,6 ± 2,1"


# ------------------------------------------------------------ Was nehme ich wann?

def test_nehmen_wechselt_nur_ueber_zwei_standardfehler():
    def diff(wert):
        return lambda b, a: d(wert[(b, a)], 1.0)

    assert E.nehmen(("steht", "geraten"), diff({("geraten", "steht"): 2.0})) == "steht"
    assert E.nehmen(("steht", "geraten"), diff({("geraten", "steht"): 2.01})) == "geraten"
    assert E.nehmen(("steht", "geraten"), diff({("geraten", "steht"): -50.0})) == "steht"
    # das Aufwendigere wird mit dem bisher Gewählten verglichen, nicht mit dem Einfachsten
    assert E.nehmen(("steht", "geraten", "filter"), diff({("geraten", "steht"): 5.0, ("filter", "geraten"): 1.0})) == "geraten"
    assert E.nehmen(("steht", "geraten", "filter"), diff({("geraten", "steht"): 1.0, ("filter", "steht"): 5.0})) == "filter"


def _wegweiser_fam(steht, geraten, gezaehlt, filt, se=1.0):
    werte = {"steht": steht, "geraten": geraten, "gezaehlt": gezaehlt, "filter": filt}
    paare = ("geraten_steht", "gezaehlt_steht", "filter_steht", "gezaehlt_geraten", "filter_geraten", "filter_gezaehlt")
    return {**{k: {"wert": v, "se": se} for k, v in werte.items()},
            "diff": {p: {"wert": werte[p.split("_")[0]] - werte[p.split("_")[1]], "se": se} for p in paare}}


AUFTEILUNG = {"diff_schiebt": {"wert": 13.7, "se": 2.3}, "diff_schiebt_nicht": {"wert": 0.6, "se": 1.5}}


def test_zaehlen_bei_auftraegen_nennt_die_schiebenden():
    assert "stammt der Vorsprung von den schiebenden Verhalten (+13,7 ± 2,3)" in E._schieben_hinweis(AUFTEILUNG)
    beide = {"diff_schiebt": {"wert": 13.7, "se": 2.3}, "diff_schiebt_nicht": {"wert": 3.1, "se": 1.5}}
    assert E._schieben_hinweis(beide) == "; Aufträge getrennt: schiebend +13,7 ± 2,3, nicht schiebend +3,1 ± 1,5"


def _reaktion(diff_p=9.0, diff_a=9.0):
    return {fam: {r: {v: {"diff": d(x, 1.0)} for v in ("bekannt", "liste")} for r in ("warten", "ausweichen")}
            for fam, x in (("P", diff_p), ("A", diff_a))}


def test_sechs_zeilen_nach_den_vormessungen():
    wegweiser = {"P": _wegweiser_fam(76.9, 82.0, 80.4, 89.4, 0.8), "A": _wegweiser_fam(69.3, 66.7, 75.7, 81.1, 1.9)}
    zeilen = E.wegweiser_zeilen(wegweiser, _reaktion(), AUFTEILUNG)
    assert [z["lage"][:2] for z in zeilen] == ["Er"] * 6
    assert zeilen[0]["nehmen"] == "**Filter**"
    assert zeilen[0]["P"] == "Filter 89,4 gegen geraten 82,0: +7,4 ± 0,8"
    assert zeilen[0]["A"] == "Filter 81,1 gegen „er bleibt stehen“ 69,3: +11,8 ± 1,9"
    assert zeilen[1]["nehmen"] == "Patrouille: **geraten**, nicht zählen. Aufträge: **zählen**"
    assert zeilen[2]["nehmen"] == f"Patrouille: **geraten**. Aufträge: {E.EINFACHSTES}"
    assert zeilen[3]["nehmen"] == "**Reaktion mitrechnen**"
    assert zeilen[4]["nehmen"] == "**Reaktion mitrechnen**, über die Liste mitteln"
    assert zeilen[5]["nehmen"].startswith("**nicht gemessen**")
    assert zeilen[3]["P"] == "wartet +9,0 ± 1,0; weicht aus +9,0 ± 1,0"


def test_reaktion_zeilen_wenn_nicht_gesichert():
    wegweiser = {"P": _wegweiser_fam(76.9, 82.0, 80.4, 89.4), "A": _wegweiser_fam(69.3, 66.7, 75.7, 81.1)}
    keine = E.wegweiser_zeilen(wegweiser, _reaktion(1.0, 1.0), AUFTEILUNG)
    assert keine[3]["nehmen"] == keine[4]["nehmen"] == "kein gesicherter Unterschied, das Einfachste nehmen (ohne Reaktionsmodell)"
    teil = E.wegweiser_zeilen(wegweiser, _reaktion(9.0, 1.0), AUFTEILUNG)
    assert teil[3]["nehmen"].startswith("**Reaktion mitrechnen**; nicht gesichert bei: Aufträge wartet, Aufträge weicht aus")


def test_tabelle_hat_je_zeile_sechs_spalten():
    wegweiser = {"P": _wegweiser_fam(76.9, 82.0, 80.4, 89.4), "A": _wegweiser_fam(69.3, 66.7, 75.7, 81.1)}
    zeilen = E.wegweiser_tabelle(E.wegweiser_zeilen(wegweiser, _reaktion(), AUFTEILUNG)).split("\n")
    assert len(zeilen) == 8 and all(z.count("|") == 7 for z in zeilen)


# ------------------------------------------------------------ Kennzahlen

def test_mittel_se_ueber_die_lager():
    erg = E.mittel_se([[1, 0], [1, 1], [0, 0]])                       # Lagermittel 0,5 / 1 / 0
    assert erg["wert"] == pytest.approx(50.0) and erg["se"] == pytest.approx(100 * 0.5 / 3 ** 0.5)


def test_anteil_waehlen_mehr_geloest_dann_weniger_schritte_dann_kleiner():
    assert E.waehle_eps({0.0: [[31, 5]], 0.9: [[30, 30]]}) == 0.9
    assert E.waehle_eps({0.0: [[9, 9]], 0.9: [[8, 9]]}) == 0.9
    assert E.waehle_eps({0.6: [[9, 9]], 0.3: [[9, 9]]}) == 0.3
