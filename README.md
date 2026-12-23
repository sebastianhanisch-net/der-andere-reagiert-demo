# ↔️ Der andere reagiert auf uns

**[→ Demo live ausprobieren](https://sebastianhanisch-der-andere-reagiert-demo.streamlit.app/)**

Ein fremder Stapler fährt in einem kleinen Palettenlager nach einer festen Regel. Steht unser Stapler neben ihm, reagiert er: Er wartet oder weicht
aus. Was bringt es, diese Reaktion beim Planen mitzurechnen? Derselbe Planer löst dieselben Aufgaben einmal mit und einmal ohne die Reaktion im Modell.

Die Demo ist das dritte und letzte der Schlussstücke „Wenn einer nicht mitmacht“ der Linie „Viele Fahrzeuge, eine Fläche“ und schließt mit der Tabelle
„Was nehme ich wann?“ über alle drei Stücke. Die drei Stücke nutzen eine eigene kleine Lagerwelt, **nicht** die Fläche der ersten acht Stücke.

## Warum dieses Problem

In den beiden Stücken davor (`um-den-anderen-herum-demo`, `wer-ist-der-andere-demo`) behandelt der andere unseren Stapler nur als Hindernis: Er
fährt nicht auf unser Feld. Hier ändert schon unsere Nähe, was er tut. Ein Planer, der das nicht weiß, rechnet mit einer falschen Bahn. Gefragt ist, wie viel das kostet, und ob
eine falsch angenommene Reaktion schlimmer ist als gar keine.

## Modell

| Größe | Bedeutung |
|---|---|
| Lager | 5×5 Felder, 3 Regale, 2 Paletten, 2 Stellplätze (kleine, selbst entworfene Instanzen) |
| Unser Zug | oben, unten, links, rechts oder warten; Paletten werden geschoben, nicht gezogen |
| Ziel | beide Paletten in höchstens 30 Schritten auf den Stellplätzen; je Schritt ziehen erst wir, dann er |
| Der andere | zwölf Verhaltensweisen je Familie: **P** Patrouille (geradeaus, sonst drehen), **A** Aufträge (pendelt zwischen zwei von drei Stationen); jeden oder jeden zweiten Schritt, schiebend oder nicht |
| Reaktion | nur wenn unser Stapler nach unserem Zug direkt neben ihm steht (oben, unten, links, rechts). **wartet:** er tut nichts, Richtung bzw. Auftrag und Takt bleiben. **weicht aus:** ein Feld von uns weg (gerade von uns weg, sonst erstes freie Feld oben, unten, links, rechts), er schiebt dabei nichts, der Takt läuft weiter, eine Patrouille blickt danach in die Ausweichrichtung; geht nichts, bleibt er stehen |
| Beobachtet | unser Feld, sein Feld, Paletten; sein verborgener Zustand (Richtung, Auftrag, Takt) ist im Hauptvergleich ebenfalls bekannt |

Bei bekannter Regel und richtiger Reaktion ist der mitrechnende Planer **optimal** (deterministische Welt, kürzester Weg). Gemessen wird also, wie
viel das falsche Modell kostet, nicht ob ein Verfahren „besser“ ist.

## Methodik

* **Planer mit und ohne Reaktion:** Beide lesen nach jedem Schritt Feld, Richtung und Takt neu ab und gehen den ersten Zug eines kürzesten Weges in
  ihrem Modell (Rückwärtssuche über Lage × sein Zustand). „ohne“ rechnet wie in den Stücken davor: Wir sind für ihn nur ein Hindernis.
* **Liste:** Derselbe Planer, der das Verhalten nicht kennt, sondern nur die Familie: Gewichte über alle zwölf Verhalten, nach jeder Beobachtung wird
  gestrichen, gespielt wird der Zug mit den kleinsten gewichteten Restzügen.
* **Festlegungen:** Gleichstand: erster Zug in der Reihenfolge oben, unten, links, rechts, warten. Wiederholt sich eine Lage, zieht der Planer mit
  einem Anteil zufällig, nur unter Zügen, nach denen das Lager ohne den anderen lösbar bleibt. Sackgasse (laut Modell kein Weg): planen, als stünde er
  still. Die Anteile (0, 0,3, 0,6 oder 0,9 je Lauf, mehr gelöst, dann weniger Schritte, dann der kleinere) wurden auf den Lagern 20000 bis 20009
  gewählt und sind eingefroren (Tabellen unten). Bei bekannter Regel und richtiger Annahme ist der Anteil 0.
* **Messung:** Testlager 10000 bis 10029, je Lager 36 Aufgaben (3 je Verhalten), also 1080 Aufgaben je Familie. Anteile gelöster Aufgaben in %,
  Differenzen in Punkten, gepaart je Aufgabe, ± Standardfehler (SE) über die 30 Lager. „Gesichert“ heißt: Betrag über zwei Standardfehler.

**Eingefrorene Anteile der Zufallszüge, Regel bekannt** (Zeile = wie er wirklich reagiert, je Familie die Annahme des Planers: reagiert nicht / wartet / weicht aus):

| Welt | Patrouille | Aufträge |
|---|---|---|
| reagiert nicht | 0 / 0,6 / 0,6 | 0 / 0,3 / 0,9 |
| wartet | 0,9 / 0 / 0,9 | 0,9 / 0 / 0,9 |
| weicht aus | 0,3 / 0 / 0 | 0,9 / 0 / 0 |

**Mit der Liste** (mit / ohne Reaktion im Modell):

| Welt | Patrouille | Aufträge |
|---|---|---|
| wartet | 0,9 / 0,9 | 0,6 / 0,9 |
| weicht aus | 0 / 0,3 | 0,3 / 0,9 |

## Befunde

**Mitrechnen löst mehr** (Regel und Reaktion bekannt, 1080 Aufgaben je Zelle, 30 Schritte, Standardfehler über die 30 Lager):

| Familie, Reaktion | mit Reaktion | ohne Reaktion | Differenz |
|---|---|---|---|
| Patrouille, wartet | 89,2 % | 79,7 % | +9,4 ± 1,0 |
| Patrouille, weicht aus | 96,5 % | 88,0 % | +8,5 ± 1,0 |
| Aufträge, wartet | 81,3 % | 75,2 % | +6,1 ± 0,9 |
| Aufträge, weicht aus | 94,9 % | 81,8 % | +13,1 ± 1,8 |

In keiner dieser 1080 Aufgaben je Zelle löste nur der Planer ohne Reaktion, und er war in keiner schneller (bei bekannter Regel ist „mit“ optimal).
Auch ohne Reaktion im Modell werden 75 bis 88 % gelöst: in dieser Welt reicht oft der einfache Weg.

**Auch mit der Liste statt der Regel** (gleiche Aufgaben, Verhalten nur als Liste bekannt, Art der Reaktion bekannt):

| Familie, Reaktion | mit Reaktion | ohne Reaktion | Differenz |
|---|---|---|---|
| Patrouille, wartet | 84,4 % | 76,5 % | +8,0 ± 1,0 |
| Patrouille, weicht aus | 93,0 % | 87,7 % | +5,3 ± 1,2 |
| Aufträge, wartet | 77,1 % | 72,8 % | +4,4 ± 0,9 |
| Aufträge, weicht aus | 90,2 % | 80,3 % | +9,9 ± 1,3 |

**Die falsche Annahme** (Regel bekannt, 1080 Aufgaben je Zelle; Zeile = wie er wirklich reagiert, Spalte = was der Planer annimmt; gelöst in %):

| Patrouille | reagiert nicht | wartet | weicht aus |
|---|---|---|---|
| reagiert nicht | **92,5** | 89,5 | 84,8 |
| wartet | 79,7 | **89,2** | 73,6 |
| weicht aus | 88,0 | 91,2 | **96,5** |

| Aufträge | reagiert nicht | wartet | weicht aus |
|---|---|---|---|
| reagiert nicht | **84,0** | 81,6 | 72,2 |
| wartet | 75,2 | **81,3** | 63,7 |
| weicht aus | 81,8 | 85,7 | **94,9** |

* Die richtige Annahme ist in jeder der sechs Zeilen am besten; jede der zwölf falschen Zellen liegt gesichert darunter (2,4 bis 17,6 Punkte).
* Wartet er und man unterstellt „weicht aus“, ist das **schlechter als gar keine Reaktion**: −6,1 ± 1,0 (Patrouille) und −11,5 ± 1,3 (Aufträge) Punkte.
* Umgekehrt ist es anders: Weicht er aus und man unterstellt „wartet“, ist das besser als gar keine (+3,2 ± 0,8 und +4,0 ± 1,0).
* Reagiert er nicht, kostet jedes Reaktionsmodell etwas (2,4 bis 11,8 Punkte).
* Weicht er aus, löst der mitrechnende Planer sogar mehr als in der Welt ohne Reaktion (+4,0 ± 0,6 und +10,9 ± 1,3 Punkte). Der Vorsprung ist bei
  schiebenden Verhalten größer (+5,7 und +18,9 Punkte) als bei nicht schiebenden (+2,2 und +3,0). Woran er liegt, ist **nicht gesondert gemessen**;
  denkbar: Man kann ihn durch Danebenstehen wegschicken, und beim Ausweichen schiebt er nie Paletten.

**Wie oft die Reaktion greift:** Unser Stapler steht in 12,0 bis 21,2 % der Schritte neben dem anderen (Planer mit richtiger Reaktion, bekannte
Regel, nur Schritte vor dem Lösen). Stillstand (10 Schritte ohne Bewegung am Ende) ist nicht der Hauptgrund für den Abstand: Von den ohne
Reaktionsmodell ungelösten Aufgaben betrifft er höchstens 9,6 % (Patrouille wartet: 21 von 219), und selbst wenn alle stillstehenden Aufgaben
zu den nur mit Modell gelösten gehörten, wäre das höchstens ein Drittel davon (Aufträge wartet: 22 gegen 66).

### Das Handbeispiel

2×4 Felder ohne Regale, **gesucht, nicht zufällig**; Z = Stellplatz, P = Palette, E = er (Patrouille, blickt links, kehrt bei Hindernis um, weicht
aus), W = wir:

```
Z P E W
. . . .
```

Mit Reaktion 3 Schritte (oben gegen den Rand, er weicht nach unten aus, dann links, links), ohne 5 Schritte (unten, oben, links, oben, links).
Bewertung am Start für oben, unten, links, rechts, warten: mit 3, 5, 3, 3, 3; ohne 6, 5, 6, 6, 6.

### Was nehme ich wann?

Vom Einfachen zum Aufwendigen; gewechselt wird nur, wenn das Aufwendigere das bisher Gewählte um mehr als zwei Standardfehler der gepaarten
Differenz übertrifft. Gelöst in 30 Schritten in %, je Familie 1080 Aufgaben. Die Zeilen 1 bis 3 stammen aus `wer-ist-der-andere-demo` (eingefrorene
`wda_zahlen.json`, Block `wegweiser`, hier als Kopie).

| Lage | Nehmen | Patrouille | Aufträge |
|---|---|---|---|
| Er reagiert nicht; Liste seiner Verhalten | **Filter** | Filter 89,9 gegen geraten 82,9: +7,0 ± 0,9 | Filter 81,1 gegen „er bleibt stehen“ 69,1: +12,0 ± 1,5 |
| Er reagiert nicht; keine Liste, 1000 Schritte beobachtet | Patrouille geraten, Aufträge zählen | gezählt 81,7 gegen geraten 82,9: −1,2 ± 0,7 | gezählt 76,2 gegen „er bleibt stehen“ 69,1: +7,1 ± 1,5 |
| Er reagiert nicht; keine Liste, nicht beobachtet | Patrouille geraten, Aufträge „er bleibt stehen“ | geraten 82,9 gegen „er bleibt stehen“ 78,0: +4,9 ± 1,0 | geraten 66,6 gegen „er bleibt stehen“ 69,1: −2,5 ± 1,8 |
| Er reagiert; Regel bekannt | **Reaktion mitrechnen** | wartet +9,4 ± 1,0; weicht aus +8,5 ± 1,0 | wartet +6,1 ± 0,9; weicht aus +13,1 ± 1,8 |
| Er reagiert; nur die Liste | **Reaktion mitrechnen**, über die Liste mitteln | wartet +8,0 ± 1,0; weicht aus +5,3 ± 1,2 | wartet +4,4 ± 0,9; weicht aus +9,9 ± 1,3 |
| Er reagiert; ohne Liste | nicht gemessen, kein Rat | – | – |

„Er reagiert nicht“ heißt: Wir sind für ihn nur ein Hindernis. Der Vorsprung des Zählens bei Aufträgen (zweite Zeile) stammt von den schiebenden
Verhalten (+13,7 ± 2,3 Punkte); bei den nicht schiebenden ist er nicht messbar (+0,6 ± 1,5).

Voraussetzungen: Zeile 1: sein Verhalten steht in der Liste, er folgt ihm immer. Zeile 2: derselbe Stapler im selben Lager, 1000 beobachtete
Schritte. Zeilen 2 und 3: ob er schiebt, wird nicht gelernt, sondern je Familie angenommen (Patrouille nein, Aufträge ja, für die Hälfte der
Verhalten falsch); die Annahme und der Zufallsanteil für „geraten“ stammen von Abstimmlagern derselben Familie. Zeilen 4 und 5: die richtige Art
der Reaktion ist bekannt, in Zeile 4 auch Regel, Richtung bzw. Auftrag und Takt.

Das gilt für 5×5, kleine selbst entworfene Familien und 30 Schritte, nicht für echte Lager. Die Zeilen sind nicht untereinander vergleichbar (mit und
ohne Reaktion sind andere Welten, und „ohne“ in den Zeilen 4 und 5 kennt Regel bzw. Liste, nicht „er bleibt stehen“). Die falsche Reaktion anzunehmen
kann schlechter sein als gar keine; ist die Art der Reaktion unbekannt, ist das nicht gemessen.

## Ehrliche Grenzen

* Ein anderer in einem 5×5-Lager; Verhaltensweisen und beide Reaktionen sind selbst entworfen. Über wirkliche Lager oder Menschen sagt das nichts.
* Der andere hat keine eigenen Ziele gegen uns: kein Verhandeln, keine Kooperation, kein Gegenspieler.
* Die Art der Reaktion ist im Modell **vorgegeben**, sie wird nicht aus Beobachtungen gelernt.
* Der Zustand (Richtung, Auftrag, Takt) ist im Hauptvergleich bekannt.
* „weicht aus“ ist eine selbst gesetzte Regel: Man kann ihn durch Danebenstehen verschieben, und dabei schiebt er nie Paletten. Was davon den
  Vorsprung gegenüber der Welt ohne Reaktion ausmacht, ist nicht gemessen.
* Die Liste ist ein einfacher Filter mit Mittelung der Kosten (QMDP-artig), kein optimales Verfahren.

## Befunde und Korrekturen gegenüber dem Plan

* Die Zeilen 1 bis 3 der Tabelle nutzen die Zahlen von Stück 10 aus allen 1080 Aufgaben (Block `wegweiser`), nicht den im Plan genannten Teil von 540.
* Die Zahlen dieser Demo gleichen der Vormessung: Welt, Fälle und Planer sind dieselben, die Zufallszug-Anteile wurden auf den Abstimmlagern neu
  gewählt und kamen gleich heraus. Zwölf Hypothesen waren vor dem Messlauf mit Schwellen festgehalten, in Kenntnis der Vormessung mit denselben
  Fällen, also keine blinden Vorhersagen. Elf trafen ein; verfehlt wurde beim ersten Stand die zur Rechenzeit.
* Die Rechenzeit je Klick lag beim ersten Stand knapp über der Schwelle von 2 s lokal; seit die Übergänge ohne Reaktion wiederverwendet werden und
  das Lager je Nummer einmal gebaut wird, liegen 72 geprüfte Fälle darunter (längster 1,53 s, Messung dieser README, nicht im Test).
* Keine Neuheitsaussage: Planen mit Reaktion des anderen ist Gegenstand der Forschung (Sadigh u. a. 2016, Trautman und Krause 2010).

## Verifikation

* **Zweiter Rechenweg** (`tests/orakel_welt.py`): dieselben Regeln neu geschrieben (Felder als Zeile und Spalte, Paletten als Menge), Planer als
  Vorwärtssuchen, Liste mit Brüchen. Geprüft: Übergänge (je Verhalten 360 Lagen), der Planer mit bekannter Regel auf ausgewählten Aufgaben des
  Testlagers 10000, der Planer mit Liste auf kleinen Lagern, die Rückwärtssuche gegen den Kern und gegen das Aufzählen aller Zugfolgen bis 5 Schritte.
* **Kern:** die Dateien `pm_*` und `pn_*` sind aus dem gemeinsamen Rechenkern der drei Stücke unverändert kopiert, mit Prüfsummen im Test.
* **Messung:** `python tools/dar_messen.py --check` misst alles neu und vergleicht mit `dar_zahlen.json`; im Test werden alle Blöcke aus den Rohdaten
  neu berechnet und je Familie ein Testlager neu gemessen.
* **Test-Zahl:** 134 Tests (`pytest --collect-only`).

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Seite: Handbeispiel, drei Versuche, Grenzen, Formeln, „Was nehme ich wann?“ |
| `dar_constants.py` | Regler-Grenzen, Messfestlegungen, eingefrorene Anteile, Farben |
| `pm_rng.py`, `pm_welt.py`, `pn_fremd.py`, `pn_agenten.py`, `pn_reaktion.py` | unveränderter Kern (Zufall, Lager, der andere, Planer-Rückfälle, Reaktion) |
| `dar_suche.py` | schnellere Rückwärtssuche und Modell mit Reaktion |
| `dar_planer.py` | die beiden Planer (Regel bekannt, Liste) |
| `dar_lauf.py` | Spielen, Aufgaben, Aufzeichnung |
| `dar_messung.py`, `tools/dar_messen.py`, `dar_zahlen.json` | vorgerechnete Zahlen, erzeugen und prüfen |
| `dar_evaluation.py` | Kennzahlen, Verdikte, Tabelle |
| `dar_fall.py`, `dar_visualization.py`, `dar_presets.py`, `dar_layout.py`, `modul_frisch.py` | Live-Fall, Abbildungen, Permalink, Kopf, Nachladen nach Updates |

## Bewusst nicht enthalten

* Die Reaktion aus Beobachtungen lernen (unbekannte Art der Reaktion).
* Mehrere andere, größere Lager, andere Arten von Reaktion.
* Einen Gegner mit eigenen Zielen (siehe `stackelberg-demo`) oder den schlimmsten Gegenzug (`minimax-demo`).
* Presets, Zufalls-Seed-Regler, PDF-Export.

## Lokal ausführen

```
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```
pip install -r requirements-dev.txt
pytest tests -q
```

Gebaut mit Streamlit, Plotly und NumPy.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
