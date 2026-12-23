"""Kennzahlen aus den eingefrorenen Rohdaten (`dar_zahlen.json`), die Verdikte als reine Funktionen (Art, Text) und die Tabelle „Was nehme ich wann?“.

Rohdaten je Familie: `schritte[Lauf]` als [30 Lager][36 Fälle] (31 = nicht in 30 Schritten gelöst). „Punkte“ sind Prozentpunkte, der Standardfehler (SE)
wird über die 30 Lager gebildet, Differenzen gepaart je Fall. „Gesichert“ heißt: Betrag über zwei Standardfehler."""

import json
from pathlib import Path

import numpy as np

import dar_constants as C

ZAHLEN = Path(__file__).resolve().parent / "dar_zahlen.json"
H = C.HORIZONT
OFT = 50.0              # ab so viel Prozent ohne Reaktionsmodell steht „oft reicht der einfache Weg“ da


def lade(pfad=ZAHLEN) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


# ------------------------------------------------------------ Kennzahlen

def mittel_se(werte) -> dict:
    """werte [Lager][Fall]: {Mittel in Prozentpunkten, Standardfehler über die Lager}."""
    w = np.asarray(werte, dtype=np.float64)
    je = w.mean(axis=1)
    se = float(je.std(ddof=1) / np.sqrt(len(je))) if len(je) > 1 else 0.0
    return {"wert": 100.0 * float(w.mean()), "se": 100.0 * se}


def geloest(schritte) -> np.ndarray:
    return (np.asarray(schritte) <= H).astype(np.float64)


def waehle_eps(je_eps: dict) -> float:
    """{Anteil: [Lager][Fall] Schrittzahlen} -> Anteil mit den meisten gelösten Fällen; Gleichstand: weniger Schritte im Mittel, dann der kleinere."""
    werte = []
    for eps, schritte in je_eps.items():
        z = np.asarray(schritte)
        werte.append((-(z <= H).mean(), z.mean(), float(eps)))
    return min(werte)[2]


def lauf_name(art: str, welt: str, rest: str) -> str:
    return f"{art}|{welt}|{rest}"


def paar(fam_roh: dict, regel: str, variante: str) -> tuple:
    """(mit, ohne) als 0/1-Felder für die Reaktion `regel`; variante „bekannt“ oder „liste“."""
    s = fam_roh["schritte"]
    if variante == "bekannt":
        return geloest(s[lauf_name("bekannt", regel, regel)]), geloest(s[lauf_name("bekannt", regel, "keine")])
    return geloest(s[lauf_name("liste", regel, "mit")]), geloest(s[lauf_name("liste", regel, "ohne")])


def block_reaktion(roh: dict) -> dict:
    erg = {}
    for fam in C.FAMILIEN:
        erg[fam] = {}
        for regel in C.REAKTIONEN:
            erg[fam][regel] = {}
            for variante in ("bekannt", "liste"):
                mit, ohne = paar(roh[fam], regel, variante)
                erg[fam][regel][variante] = {"mit": mittel_se(mit), "ohne": mittel_se(ohne), "diff": mittel_se(mit - ohne)}
    return erg


def block_falsch(roh: dict) -> dict:
    """3×3: Welt -> Annahme -> Anteil gelöst, minus richtige Annahme und minus „keine Reaktion angenommen“ (gepaart)."""
    erg = {}
    for fam in C.FAMILIEN:
        erg[fam] = {}
        s = roh[fam]["schritte"]
        for welt in C.WELTEN:
            erg[fam][welt] = {}
            richtig = geloest(s[lauf_name("bekannt", welt, welt)])
            keine = geloest(s[lauf_name("bekannt", welt, "keine")])
            for annahme in C.WELTEN:
                x = geloest(s[lauf_name("bekannt", welt, annahme)])
                erg[fam][welt][annahme] = {**mittel_se(x), "minus_richtig": mittel_se(x - richtig), "minus_keine": mittel_se(x - keine)}
    return erg


def block_zaehlungen(roh: dict) -> dict:
    """Zählungen für die Sätze der README: wer löst was, wie lang, Stillstand, Nähe."""
    erg = {}
    for fam in C.FAMILIEN:
        erg[fam] = {}
        s = roh[fam]["schritte"]
        for regel in C.REAKTIONEN:
            a = np.asarray(s[lauf_name("bekannt", regel, regel)])
            b = np.asarray(s[lauf_name("bekannt", regel, "keine")])
            nah, gez = roh[fam]["nahe"][regel], roh[fam]["gezaehlt"][regel]
            erg[fam][regel] = {
                "nur_mit": int(((a <= H) & (b > H)).sum()), "nur_ohne": int(((a > H) & (b <= H)).sum()),
                "keiner": int(((a > H) & (b > H)).sum()), "laenger": int((a > b).sum()),
                "ungeloest_mit": int((a > H).sum()), "still_mit": int(roh[fam]["still"][lauf_name("bekannt", regel, regel)]),
                "ungeloest_ohne": int((b > H).sum()), "still_ohne": int(roh[fam]["still"][lauf_name("bekannt", regel, "keine")]),
                "nahe_prozent": 100.0 * nah / gez,
            }
    return erg


def block_hilft(roh: dict) -> dict:
    """Je Familie: richtige Annahme bei „weicht aus“ minus richtige Annahme in der Welt ohne Reaktion, gepaart je Fall."""
    erg = {}
    for fam in C.FAMILIEN:
        s = roh[fam]["schritte"]
        erg[fam] = mittel_se(geloest(s[lauf_name("bekannt", "ausweichen", "ausweichen")]) - geloest(s[lauf_name("bekannt", "keine", "keine")]))
    return erg


def auswertung(roh: dict) -> dict:
    return {"reaktion": block_reaktion(roh), "falsch": block_falsch(roh), "zaehlungen": block_zaehlungen(roh),
            "ausweichen_hilft": block_hilft(roh)}


# ------------------------------------------------------------ Texte

def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Schreibweise mit fester Stellenzahl und Minuszeichen."""
    text = f"{abs(x):.{stellen}f}".replace(".", ",")
    return ("−" + text) if x < 0 and float(f"{abs(x):.{stellen}f}") != 0 else text


def mit_vorzeichen(x: float) -> str:
    return ("+" if x > 0 and zahl(x) != "0,0" else "") + zahl(x)


def pm(d: dict) -> str:
    """„+9,4 ± 1,0“."""
    return f"{mit_vorzeichen(d['wert'])} ± {zahl(d['se'])}"


def schritte_text(n: int) -> str:
    return "1 Schritt" if n == 1 else f"{n} Schritte"


def in_schritten(n: int) -> str:
    return "1 Schritt" if n == 1 else f"{n} Schritten"


def gesichert(d: dict) -> bool:
    """Betrag der gepaarten Differenz über zwei Standardfehler."""
    return abs(d["wert"]) > 2 * d["se"]


def verdict_lauf(mit: int, ohne: int) -> tuple:
    """Experiment 1: Schrittzahlen beider Planer (31 = nicht in 30 gelöst)."""
    if mit > H:
        return "warning", (f"Auch mit Reaktion im Modell wird die Aufgabe nicht in {H} Schritten gelöst. Das liegt nicht am Modell: Mit richtiger "
                           "Reaktion findet dieser Planer den kürzesten Weg.")
    if ohne > H:
        return "success", f"Ohne Reaktion im Modell wird die Aufgabe nicht in {H} Schritten gelöst, mit ihr in {in_schritten(mit)}."
    if ohne == mit:
        return "info", "Beide Planer brauchen gleich viele Schritte, hier reicht der Planer ohne Reaktion."
    if ohne < mit:
        raise ValueError("Der Planer mit Reaktion kann bei bekannter Regel nicht länger brauchen als der ohne.")
    return "success", f"Mitrechnen spart in diesem Lauf {schritte_text(ohne - mit)}."


def verdict_viele(z: dict) -> tuple:
    """Experiment 2: `z` = reaktion[fam][regel]["bekannt"]."""
    d, ohne = z["diff"], z["ohne"]["wert"]
    if d["wert"] > 2 * d["se"]:
        kind, text = "success", f"Mitrechnen löst {zahl(d['wert'])} Punkte mehr."
    else:
        kind, text = "info", "Der Unterschied ist kleiner als die Unsicherheit."
    if ohne >= OFT:
        text += f" Schon ohne Reaktion werden {zahl(ohne)} % gelöst: oft reicht der einfache Weg."
    return kind, text


def satz_liste(z: dict) -> str:
    """Zu Experiment 2 mit erschlossener Regel: `z` = reaktion[fam][regel]["liste"]."""
    d = z["diff"]
    urteil = "ist gesichert" if d["wert"] > 2 * d["se"] else "ist nicht gesichert"
    return (f"Kennt der Planer nur die Liste der zwölf Verhalten und mittelt er über die noch möglichen, löst er mit Reaktion im Modell "
            f"{zahl(z['mit']['wert'])} % und ohne sie {zahl(z['ohne']['wert'])} % der Aufgaben. Der Unterschied von {pm(d)} Punkten {urteil}.")


def zelle_art(welt: str, annahme: str, zelle: dict) -> str:
    """Einordnung einer Zelle der 3×3-Tabelle: „richtig“, „kostet_nichts“, „schlechter“, „besser“ (als gar keine), „wie_keine“, „kostet“ (nur bei
    der Annahme „keine“). Besser und schlechter nur über zwei Standardfehler der gepaarten Differenz."""
    if welt == annahme:
        return "richtig"
    verlust = zelle["minus_richtig"]
    if not (-verlust["wert"] > 2 * verlust["se"]):
        return "kostet_nichts"
    if annahme == "keine":
        return "kostet"
    d = zelle["minus_keine"]
    if d["wert"] < -2 * d["se"]:
        return "schlechter"
    if d["wert"] > 2 * d["se"]:
        return "besser"
    return "wie_keine"


ZELLE_KURZ = {
    "richtig": "richtig", "kostet_nichts": "kostet nichts Messbares", "schlechter": "schlechter als gar keine",
    "besser": "besser als gar keine", "wie_keine": "nicht messbar anders als gar keine", "kostet": "kostet gegenüber richtig",
}


NEBENSATZ = {"keine": "nicht reagiert", "warten": "wartet", "ausweichen": "ausweicht"}


def verdict_falsch(welt: str, zeile: dict) -> tuple:
    """Experiment 3 für die Welt `welt`; `zeile` = falsch[fam][welt]."""
    arten = {a: zelle_art(welt, a, zeile[a]) for a in C.WELTEN}
    falsche = [a for a in C.WELTEN if a != welt]
    saetze = []
    if all(arten[a] != "kostet_nichts" for a in falsche):
        saetze.append(f"Wenn er {NEBENSATZ[welt]}, ist die richtige Annahme am besten.")
    else:
        saetze.append(f"Hier geht es um den Fall: Er {C.REAKTION_NAME[welt]}.")
    for a in falsche:
        art, verlust = arten[a], -zeile[a]["minus_richtig"]["wert"]
        if a == "keine":
            if art == "kostet_nichts":
                saetze.append("Gar keine Reaktion anzunehmen kostet hier nichts.")
            else:
                saetze.append(f"Gar keine Reaktion anzunehmen kostet {zahl(verlust)} Punkte.")
            continue
        name = f"„{C.REAKTION_NAME[a]}“"
        if art == "kostet_nichts":
            saetze.append(f"Die falsche Annahme {name} kostet hier nichts.")
        elif art == "schlechter":
            saetze.append(f"Die falsche Annahme {name} ist schlechter als gar keine ({zahl(verlust)} Punkte unter der richtigen).")
        elif art == "besser":
            saetze.append(f"Die falsche Annahme {name} ist hier trotzdem besser als gar keine ({zahl(verlust)} Punkte unter der richtigen).")
        else:
            saetze.append(f"Die falsche Annahme {name} ist nicht messbar anders als gar keine ({zahl(verlust)} Punkte unter der richtigen).")
    kind = "warning" if "schlechter" in arten.values() else "info"
    return kind, " ".join(saetze)


def satz_gegenfall(zeile_keine: dict) -> str:
    """Zu Experiment 3: die Welt ohne Reaktion; `zeile_keine` = falsch[fam]["keine"]."""
    teile = []
    for annahme in C.REAKTIONEN:
        name = f"„{C.REAKTION_NAME[annahme]}“"
        if zelle_art("keine", annahme, zeile_keine[annahme]) == "kostet_nichts":
            teile.append(f"{name} zu unterstellen kostet nichts Messbares")
        else:
            teile.append(f"{name} zu unterstellen kostet {zahl(-zeile_keine[annahme]['minus_richtig']['wert'])} Punkte")
    return f"**Gegenfall:** Reagiert er nicht, gibt es nichts mitzurechnen; {', '.join(teile)}."


def satz_hilft(falsch_fam: dict, d: dict) -> str:
    """Weicht er aus, löst der mitrechnende Planer mehr als in der Welt ohne Reaktion (nur wenn gesichert); `d` = ausweichen_hilft[fam]."""
    if not d["wert"] > 2 * d["se"]:
        return ""
    return (f"Weicht er aus, löst der mitrechnende Planer sogar mehr als in der Welt ohne Reaktion ({zahl(falsch_fam['ausweichen']['ausweichen']['wert'])} % "
            f"gegen {zahl(falsch_fam['keine']['keine']['wert'])} %, gepaart {pm(d)} Punkte). Woran das liegt, ist nicht gesondert gemessen. "
            "Denkbar: Man kann ihn durch Danebenstehen wegschicken, und beim Ausweichen schiebt er nie Paletten.")


# ------------------------------------------------------------ Was nehme ich wann?

VERFAHREN = {"steht": "„er bleibt stehen“", "geraten": "geraten", "gezaehlt": "gezählt", "filter": "Filter", "ohne": "ohne", "mit": "mit"}
NEHMEN = {"steht": "„er bleibt stehen“", "geraten": "**geraten**", "gezaehlt": "**zählen**", "filter": "**Filter**"}
EINFACHSTES = "kein gesicherter Unterschied, das Einfachste nehmen („er bleibt stehen“)"


def nehmen(reihenfolge, diff) -> str:
    """Vom Einfachen zum Aufwendigen: gewechselt wird nur, wenn das Aufwendigere das bisher gewählte um mehr als zwei Standardfehler der gepaarten
    Differenz übertrifft. `diff(b, a)` = {wert, se} für „b minus a“."""
    best = reihenfolge[0]
    for verfahren in reihenfolge[1:]:
        d = diff(verfahren, best)
        if d["wert"] > 2 * d["se"]:
            best = verfahren
    return best


def _diff_weg(w: dict):
    """`diff(b, a)` aus dem Block `wegweiser[fam]` (er speichert jede Differenz nur in einer Richtung)."""
    def diff(b, a):
        name = f"{b}_{a}"
        if name in w["diff"]:
            return w["diff"][name]
        d = w["diff"][f"{a}_{b}"]
        return {"wert": -d["wert"], "se": d["se"]}
    return diff


def _zelle_ohne_reaktion(w: dict, reihenfolge) -> str:
    """Vergleich des aufwendigsten Verfahrens mit dem, das bis dahin gewählt war."""
    diff = _diff_weg(w)
    letztes, davor = reihenfolge[-1], nehmen(reihenfolge[:-1], diff)
    return (f"{VERFAHREN[letztes]} {zahl(w[letztes]['wert'])} gegen {VERFAHREN[davor]} {zahl(w[davor]['wert'])}: "
            f"{pm(diff(letztes, davor))}")


def _wahl_text(w: dict, reihenfolge) -> str:
    best = nehmen(reihenfolge, _diff_weg(w))
    if best == reihenfolge[0]:
        return EINFACHSTES
    text = NEHMEN[best]
    if reihenfolge[-1] == "gezaehlt" and best == "geraten":
        text += ", nicht zählen"
    return text


def _zusammen(je_fam: dict) -> str:
    """Gleiche Ratschläge in beiden Familien einmal, sonst je Familie."""
    if je_fam["P"] == je_fam["A"]:
        return je_fam["P"]
    return f"Patrouille: {je_fam['P']}. Aufträge: {je_fam['A']}"


def _zelle_reaktion(reaktion_fam: dict, variante: str) -> str:
    return "; ".join(f"{C.REAKTION_NAME[r]} {pm(reaktion_fam[r][variante]['diff'])}" for r in C.REAKTIONEN)


def _wahl_reaktion(reaktion: dict, variante: str, zusatz: str) -> str:
    wahl = {(fam, r): nehmen(("ohne", "mit"), lambda b, a, fam=fam, r=r: reaktion[fam][r][variante]["diff"])
            for fam in C.FAMILIEN for r in C.REAKTIONEN}
    mit = [k for k, v in wahl.items() if v == "mit"]
    if len(mit) == len(wahl):
        return "**Reaktion mitrechnen**" + zusatz
    if not mit:
        return "kein gesicherter Unterschied, das Einfachste nehmen (ohne Reaktionsmodell)"
    ohne = ", ".join(f"{C.FAMILIE_NAME[f]} {C.REAKTION_NAME[r]}" for f, r in wahl if wahl[(f, r)] == "ohne")
    return f"**Reaktion mitrechnen**{zusatz}; nicht gesichert bei: {ohne} (dort das Einfachste nehmen)"


def _schieben_hinweis(aufteilung: dict) -> str:
    """Zeile „beobachtet“, Aufträge: woher der Vorsprung des Zählens kommt. `aufteilung` = `ohne_liste.A` aus `wda_zahlen.json`."""
    s, n = aufteilung["diff_schiebt"], aufteilung["diff_schiebt_nicht"]
    if s["wert"] > 2 * s["se"] and not n["wert"] > 2 * n["se"]:
        return (f"; bei Aufträgen stammt der Vorsprung von den schiebenden Verhalten ({pm(s)}), bei den nicht schiebenden ist er nicht "
                f"messbar ({pm(n)})")
    return f"; Aufträge getrennt: schiebend {pm(s)}, nicht schiebend {pm(n)}"


def wegweiser_zeilen(wegweiser: dict, reaktion: dict, aufteilung: dict) -> list:
    """Die sechs Zeilen. `wegweiser` = eingefrorener Block aus `wda_zahlen.json`, `reaktion` = Block dieser Demo, `aufteilung` siehe
    `_schieben_hinweis`."""
    ohne_reaktion = [
        ("Er reagiert nicht; wir haben die Liste seiner Verhalten", ("steht", "geraten", "filter"),
         "sein Verhalten steht in der Liste, er folgt ihm immer", "`wer-ist-der-andere-demo`"),
        ("Er reagiert nicht; keine Liste, 1000 Schritte beobachtet", ("steht", "geraten", "gezaehlt"),
         "derselbe Stapler im selben Lager, 1000 beobachtete Schritte; ob er schiebt, wird nicht gelernt, sondern je Familie angenommen "
         "(Patrouille nein, Aufträge ja, auch für die Hälfte, bei der das nicht stimmt)" + _schieben_hinweis(aufteilung),
         "`wer-ist-der-andere-demo`"),
        ("Er reagiert nicht; keine Liste, nicht beobachtet", ("steht", "geraten"),
         "„geraten“ bekommt Schiebe-Annahme (Patrouille nein, Aufträge ja) und Zufallsanteil von den Abstimmlagern derselben Familie, ganz ohne "
         "Wissen ist das nicht", "`wer-ist-der-andere-demo`"),
    ]
    zeilen = []
    for lage, reihenfolge, voraussetzung, quelle in ohne_reaktion:
        zeilen.append({"lage": lage, "nehmen": _zusammen({f: _wahl_text(wegweiser[f], reihenfolge) for f in C.FAMILIEN}),
                       "P": _zelle_ohne_reaktion(wegweiser["P"], reihenfolge), "A": _zelle_ohne_reaktion(wegweiser["A"], reihenfolge),
                       "voraussetzung": voraussetzung, "quelle": quelle})
    for lage, variante, zusatz, voraussetzung in (
            ("Er reagiert; Regel bekannt", "bekannt", "", "Regel, Richtung bzw. Auftrag, Takt und die richtige Art der Reaktion bekannt"),
            ("Er reagiert; nur die Liste", "liste", ", über die Liste mitteln",
             "Verhalten in der Liste; die richtige Art der Reaktion bekannt")):
        zeilen.append({"lage": lage, "nehmen": _wahl_reaktion(reaktion, variante, zusatz),
                       "P": _zelle_reaktion(reaktion["P"], variante), "A": _zelle_reaktion(reaktion["A"], variante),
                       "voraussetzung": voraussetzung, "quelle": "diese Seite"})
    zeilen.append({"lage": "Er reagiert; ohne Liste", "nehmen": "**nicht gemessen**, kein Rat", "P": "–", "A": "–", "voraussetzung": "–",
                   "quelle": "–"})
    return zeilen


def wegweiser_tabelle(zeilen: list) -> str:
    """Markdown-Tabelle aus den Zeilen."""
    kopf = "| Lage | Nehmen | Patrouille | Aufträge | Voraussetzung | gemessen in |\n|---|---|---|---|---|---|\n"
    return kopf + "\n".join(
        f"| {z['lage']} | {z['nehmen']} | {z['P']} | {z['A']} | {z['voraussetzung']} | {z['quelle']} |" for z in zeilen)
