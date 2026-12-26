"""Der andere reagiert auf uns - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Drittes und letztes der Schlussstücke „Wenn einer nicht mitmacht“ der Linie „Viele Fahrzeuge, eine Fläche“: In einem kleinen Palettenlager fährt ein
fremder Stapler nach einer Regel und reagiert, wenn unser Stapler neben ihm steht: er wartet oder weicht aus. Derselbe Planer rechnet das einmal mit
und einmal nicht.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import dar_constants as C
import dar_evaluation as E
import dar_fall as F
import dar_visualization as V
from dar_layout import dunkles_design, kopf_css
from dar_presets import (
    VERHALTEN,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    sync_query_params,
    verhalten_zerlegen,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Der andere reagiert auf uns – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    daten = E.lade()
    return {k: daten[k] for k in ("reaktion", "falsch", "zaehlungen", "ausweichen_hilft", "wegweiser")}


@st.cache_data(show_spinner="Beide Planer fahren die Aufgabe ...", max_entries=64)
def _fall(lager: int, fam: str, j: int, regel: str):
    return F.ein_fall(lager, fam, j, regel)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in dar_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("↔️ Der andere reagiert auf uns")
st.markdown(
    """
Ein **fremder Stapler** fährt in einem kleinen Palettenlager nach einer festen Regel. Steht unser Stapler neben ihm, **reagiert** er: Er wartet oder
weicht aus. Die Frage: **Was bringt es, diese Reaktion beim Planen mitzurechnen?** Derselbe Planer löst dieselben Aufgaben einmal mit und einmal ohne
die Reaktion im Modell. In den Stücken davor (`um-den-anderen-herum-demo`, `wer-ist-der-andere-demo`) behandelt er unseren Stapler nur als Hindernis:
Er fährt nicht auf unser Feld, mehr nicht. Die drei Stücke nutzen eine eigene kleine Lagerwelt (5×5 Felder, Paletten zum Schieben), **nicht** die
Fläche der ersten acht Stücke der Linie.

Weiter unten: drei **🔬 Experimente**, **🚧 Wo die Annahmen enden**, der Expander **📐 Mathematische Formulierung** und am Ende die Tabelle
**Was nehme ich wann?**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/der-andere-reagiert-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein fremder Stapler fährt nach fester Regel. Steht unser Stapler neben ihm, wartet er oder weicht aus. Ein Planer, der das weiß, rechnet die Reaktion bei jedem eigenen Zug mit. Ein zweiter Planer hält unseren Stapler nur für ein Hindernis. Beide lösen dieselben Aufgaben. Eine Tabelle zeigt außerdem, was es kostet, die falsche Reaktion anzunehmen: Das kann schlechter sein, als gar keine anzunehmen. Die Demo rechnet an ausgedachten Lagern und sagt, was sie nicht gemessen hat.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/der-andere-reagiert-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Der andere reagiert auf uns", expanded=True):
    st.markdown(
        """
1. **Das Lager** hat 5×5 Felder, 3 Regale, 2 Paletten und 2 Stellplätze. Unser Stapler zieht oben, unten, links, rechts oder **wartet** und schiebt
   Paletten (ziehen geht nicht). Ziel: beide Paletten in höchstens **30 Schritten** auf den Stellplätzen. Je Schritt ziehen **erst wir, dann er**.
2. **Der andere** fährt nach einer von zwölf Verhaltensweisen je Familie. **Patrouille:** geradeaus, ist der Weg versperrt, dreht er. **Aufträge:**
   pendelt zwischen zwei von drei Stationen. Er fährt jeden oder jeden zweiten Schritt, mit oder ohne Paletten zu schieben.
3. **Neu: Steht unser Stapler nach unserem Zug direkt neben ihm (oben, unten, links oder rechts), reagiert er.** **Wartet:** Er tut in diesem
   Schritt nichts. **Weicht aus:** Er fährt ein Feld von uns weg, zuerst gerade von uns weg, sonst auf das erste freie Nachbarfeld (oben, unten,
   links, rechts). Er schiebt dabei nichts, der Takt läuft weiter (er fährt also auch in seinem Pausenschritt), eine Patrouille blickt danach in die
   Ausweichrichtung. Geht nichts, bleibt er stehen.
4. **Zwei Planer**, beide wählen nach jedem Schritt neu den ersten Zug eines kürzesten Weges in ihrem Modell: **mit** Reaktion und **ohne** (dort
   sind wir für ihn nur ein Hindernis). Feld, Richtung und Takt liest der Planer nach jedem Schritt neu ab.
5. **Festlegungen:** Bei gleich kurzen Wegen gilt der erste Zug der Reihenfolge oben, unten, links, rechts, warten. Kommt eine Lage wieder vor, zieht
   der Planer mit einem vorab gewählten Anteil **zufällig** (gegen Endlosschleifen), nur unter Zügen, nach denen das Lager ohne den anderen lösbar
   bleibt. Der mitrechnende Planer hat bei bekannter Regel den Anteil 0, er braucht das nicht. Hat ein Modell gar keinen Weg mehr (Sackgasse), plant
   er, als stünde der andere still.
        """
    )
    st.markdown(
        """
**Ein Handbeispiel** auf 2×4 Feldern ohne Regale (gesucht, nicht zufällig gezogen). Z = Stellplatz, P = Palette, E = er (Patrouille, blickt nach
links, kehrt bei versperrtem Weg um, **weicht aus**), W = wir:

```
Z P E W
. . . .
```

* **Mit Reaktion, 3 Schritte:** „oben“ (gegen den Rand, wir bleiben stehen): Er weicht nach unten aus. Dann zweimal links, die Palette steht.
* **Ohne Reaktion, 5 Schritte:** unten, oben, links, oben, links. Der Planer glaubt, er bleibe auf seiner Bahn, und sucht deshalb einen Umweg.
* Bewertung am Start (Schritte bis gelöst im jeweiligen Modell, für oben, unten, links, rechts, warten): mit 3, 5, 3, 3, 3; ohne 6, 5, 6, 6, 6.

Keine Lage wiederholt sich in diesem Beispiel, es gibt also keinen Zufallszug.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    st.header("⚙️ Einstellungen")
    lager = st.slider("Lager", *bounds("lager_slider"), key="lager_slider", help="Die 30 Testlager der Messung.")
    code = st.selectbox("Verhalten des anderen", VERHALTEN, key="verhalten_select",
                        format_func=lambda c: F.verhalten_name(*verhalten_zerlegen(c)),
                        help="Familie (P Patrouille, A Aufträge) und Nummer. Er fährt genau nach dieser Regel, solange er nicht reagiert.")
    regel = st.radio("Seine Reaktion", C.REAKTIONEN, key="reaktion_radio", format_func=lambda r: C.REAKTION_NAME[r],
                     help="Was er tut, wenn unser Stapler nach unserem Zug neben ihm steht.")

sync_query_params({"lager_slider": int(lager), "verhalten_select": code, "reaktion_radio": regel})

lager = int(lager)
fam, j = verhalten_zerlegen(code)
daten = _daten()
karte, laeufe = _fall(lager, fam, j, regel)

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Ein Lauf")
st.caption(f"Lager {lager}, {F.verhalten_name(fam, j)}; er {C.REAKTION_NAME[regel]}. Die erste der drei Testaufgaben, Regel bekannt, 30 Schritte. "
           "Voreingestellt ist ein ausgesuchtes Beispiel, kein typisches.")
m1, m2 = st.columns(2)
for spalte, art in zip((m1, m2), C.PLANER):
    lauf = laeufe[art]
    wert = f"{lauf.schritte} Schritte" if lauf.geloest() else "nicht gelöst"
    spalte.metric(C.PLANER_NAME[art], wert)
st.plotly_chart(V.build_lauf(karte, laeufe, regel), width="stretch", key="lauf_chart")
stationen_hinweis = " Mit S markiert: die zwei Stationen, zwischen denen er pendelt." if fam == "A" else ""
st.caption("Blau: unser Stapler. Rot: der andere; hellrot die Felder neben ihm: Steht unser Stapler nach unserem nächsten Zug dort, reagiert er. "
           "Braun: Paletten; gestrichelt: Stellplätze; grau: Regale. Der gepunktete Ring zeigt, wo das Modell des Planers ihn nach dem Schritt erwartet "
           "(nicht bei Zufalls- und Sackgassenzügen), der rote Punkt, wo er wirklich steht." + stationen_hinweis)
kind, text = E.verdict_lauf(laeufe["mit"].schritte, laeufe["ohne"].schritte)
getattr(st, kind)(text)
if laeufe["ohne"].zufallszuege():
    st.caption(f"Der Planer ohne Reaktion zog in diesem Lauf {laeufe['ohne'].zufallszuege()}-mal zufällig, weil eine Lage wiederkehrte "
               "(im Bild unter dem Lager vermerkt).")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

z = daten["reaktion"][fam][regel]
st.subheader("🔬 Experiment 2: Und über viele Lager?")
st.caption(f"Vorgerechnet, Familie {C.FAMILIE_NAME[fam]} (die des eingestellten Verhaltens), er {C.REAKTION_NAME[regel]}: die Lager 10000 bis 10029, "
           "36 Aufgaben je Lager (3 je Verhalten), also 1080; gelöst in 30 Schritten. Regel und Reaktion bekannt. Fehlerbalken: Standardfehler über "
           "die 30 Lager.")
st.plotly_chart(V.build_viele(z["bekannt"]), width="stretch", key="viele_chart")
kind, text = E.verdict_viele(z["bekannt"])
getattr(st, kind)(text)
st.markdown(f"Gepaart je Aufgabe beträgt der Unterschied {E.pm(z['bekannt']['diff'])} Punkte.")
st.caption("Dieselben Aufgaben, wenn die Regel nicht bekannt ist, sondern nur die Liste der zwölf Verhalten:")
st.plotly_chart(V.build_viele(z["liste"], klein=True), width="stretch", key="viele_liste_chart")
st.markdown(E.satz_liste(z["liste"]))

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

falsch = daten["falsch"][fam]
st.subheader("🔬 Experiment 3: Was, wenn die Annahme falsch ist?")
st.caption(f"Vorgerechnet, Familie {C.FAMILIE_NAME[fam]}, Regel bekannt, 1080 Aufgaben: Zeile = wie er wirklich reagiert, Spalte = was der Planer "
           "annimmt. „reagiert nicht“ heißt: Wir sind für ihn nur ein Hindernis. Gelöst in 30 Schritten; die Einordnung vergleicht gepaart je "
           "Aufgabe (besser oder schlechter erst über zwei Standardfehler).")
kopf = "| er wirklich \\ der Planer nimmt an | " + " | ".join(C.REAKTION_NAME[a] for a in C.WELTEN) + " |\n|---|---|---|---|"
zeilen = []
for welt in C.WELTEN:
    zellen = []
    for annahme in C.WELTEN:
        zelle = falsch[welt][annahme]
        art = E.zelle_art(welt, annahme, zelle)
        zahl_text = f"{E.zahl(zelle['wert'])} %"
        zellen.append(f"**{zahl_text}** richtig" if art == "richtig" else f"{zahl_text} ({E.ZELLE_KURZ[art]})")
    name = f"**{C.REAKTION_NAME[welt]}** (eingestellt)" if welt == regel else C.REAKTION_NAME[welt]
    zeilen.append(f"| {name} | " + " | ".join(zellen) + " |")
st.markdown("\n".join([kopf] + zeilen))
kind, text = E.verdict_falsch(regel, falsch[regel])
getattr(st, kind)(text)
st.markdown(E.satz_gegenfall(falsch["keine"]) + " " + E.satz_hilft(falsch, daten["ausweichen_hilft"][fam]))

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Die Art der Reaktion ist richtig angenommen** | Die falsche Reaktion zu unterstellen kann schlechter sein als gar keine (Experiment 3). Die Reaktion aus Beobachtungen zu lernen ist hier nicht gemessen. | – |
| **Er hat keine eigenen Ziele gegen uns** | Er folgt einer festen Regel: kein Verhandeln, keine Kooperation. Antwortet der andere nach eigener Auszahlung, ist es ein anderes Modell. | `stackelberg-demo` |
| **Er ist nicht feindlich** | Wer gegen den schlimmsten Gegenzug plant, rechnet anders. | `minimax-demo` |
| **Ein anderer, ein 5×5-Lager, selbst entworfene Verhaltensweisen** | Größere Lager, mehrere andere oder andere Reaktionen sind nicht gemessen; über wirkliche Lager sagt die Seite nichts. | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/der-andere-reagiert-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Lager, die Lage, der verborgene Zustand des anderen und seine Regel samt Reaktion. Gesucht ist in jedem Schritt ein Zug, nach dem alle Paletten in möglichst wenigen Zügen auf den Stellplätzen stehen.

| Symbol | Bedeutung |
|---|---|
| $x = (c, r, s)$ | Lage: Paletten $c$, unser Feld $r$, sein Feld $s$ (beobachtbar) |
| $m$ | sein Zustand: Richtung bzw. Auftrag, Takt |
| $a$ | unser Zug: oben, unten, links, rechts oder warten |
| $u(x, a)$ | Lage nach unserem Zug |
| $f(y, m)$ | sein Schritt nach seiner Regel aus der Lage $y$ |
| $\rho(y, m)$ | seine Reaktion (warten oder ausweichen) aus der Lage $y$ |
| $N(y)$ | wahr, wenn in $y$ unser Stapler neben ihm steht |
| $d(x, m)$ | kleinste Zahl von Zügen bis gelöst im Modell |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/der-andere-reagiert-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Lager, die Lage (Paletten, unser Feld, sein Feld), sein verborgener Zustand und seine Regel samt Reaktion. Gesucht ist
in jedem Schritt ein Zug, nach dem alle Paletten in möglichst wenigen Zügen auf den Stellplätzen stehen.

| Zeichen | Bedeutung |
|---|---|
| $x = (c, r, s)$ | Lage: Paletten $c$, unser Feld $r$, sein Feld $s$ (beobachtbar) |
| $m$ | sein Zustand: Richtung bzw. Auftrag, Takt |
| $a$ | unser Zug: oben, unten, links, rechts oder warten |
| $u(x, a)$ | Lage nach unserem Zug |
| $f(y, m)$ | sein Schritt nach seiner Regel aus der Lage $y$ |
| $\rho(y, m)$ | seine Reaktion (warten oder ausweichen) aus der Lage $y$ |
| $N(y)$ | wahr, wenn in $y$ unser Stapler neben ihm steht |
| $d(x, m)$ | kleinste Zahl von Zügen bis gelöst im Modell |

**Modell ohne Reaktion:** $g(y, m) = f(y, m)$. **Modell mit Reaktion:** $g(y, m) = \rho(y, m)$ falls $N(y)$, sonst $f(y, m)$. Damit
$d(x, m) = 1$, wenn ein Zug alle Paletten stellt, sonst $d(x, m) = 1 + \min_a d\big(g(u(x, a), m)\big)$, unendlich, wenn kein Zug endlich ist.
Gerechnet wird rückwärts von den lösenden Zügen aus; gespielt wird der erste Zug mit dem kleinsten Wert.

**Die wirkliche Welt** ist immer $g$ mit seiner wahren Reaktion. Bei bekannter Regel und richtiger Reaktion ist der mitrechnende Planer deshalb
optimal: Er kommt in keinem Fall später an als ein anderer Planer. Gemessen wird also, wie viel das falsche Modell kostet.

**Liste statt Regel:** Gewicht $1/12$ je Verhalten, nach jeder Beobachtung wird gestrichen; gespielt wird der Zug mit den kleinsten gewichteten
Restzügen (Sackgasse zählt 100). Passt keine Möglichkeit mehr zur Beobachtung, beginnt der Planer von vorn.

**Zufall:** Startlagen (unser Feld und die Paletten unter den Lagen, die ohne ihn mindestens 8 Züge brauchen) und Zufallszüge kommen aus SplitMix64.
Die Anteile der Zufallszüge wurden auf zehn anderen Lagern gewählt und stehen in der README.

**Literatur.** D. Sadigh, S. S. Sastry, S. A. Seshia, A. D. Dragan (2016): Planning for Autonomous Cars that Leverage Effects on Human Actions, RSS
(wer die Reaktion des anderen modelliert, plant in Simulationsbeispielen wirksamere Züge). P. Trautman, A. Krause (2010): Unfreezing the Robot:
Navigation in Dense, Interacting Crowds, IROS (unabhängige Vorhersagen können einen Roboter erstarren lassen; wer annimmt, alle wichen ihm aus, baut
einen aufdringlichen, gefährlichen Roboter).
        """
    )

st.markdown("---")

# --- Was nehme ich wann? -------------------------------------------------------------------------------------------------------------------

st.subheader("Was nehme ich wann?")
st.markdown(
    """
Die drei Stücke zusammen. Vom Einfachen zum Aufwendigen („er bleibt stehen“, geraten, gezählt bzw. Filter; bei Reaktion: ohne, dann mit
Reaktionsmodell): Gewechselt wird nur, wenn das Aufwendigere das bisher gewählte um mehr als zwei Standardfehler der gepaarten Differenz
übertrifft. Gelöst in 30 Schritten in %, Differenzen in Punkten ± Standardfehler, je Familie 1080 Aufgaben. „Er reagiert nicht“ heißt: Wir sind
für ihn nur ein Hindernis.
"""
)
weg = daten["wegweiser"]
st.markdown(E.wegweiser_tabelle(E.wegweiser_zeilen(weg["werte"], daten["reaktion"], weg["aufteilung_A"])))
st.markdown(
    """
* 5×5, kleine selbst entworfene Familien, 30 Schritte; nichts über echte Lager.
* Zeilen nicht untereinander vergleichen: mit und ohne Reaktion sind andere Welten, und „ohne“ in den beiden Zeilen „Er reagiert“ kennt Regel bzw.
  Liste (nicht „er bleibt stehen“).
* Die falsche Reaktion anzunehmen kann schlechter sein als gar keine (Experiment 3). Ist die Art der Reaktion unbekannt, ist das nicht gemessen.
"""
)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
