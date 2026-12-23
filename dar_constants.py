"""Konstanten: Regler-Grenzen, Messfestlegungen, eingefrorene Zufallszug-Anteile und Farben. Es gibt keine Presets, weil der Plan keine vorsieht."""

LAGER_ERSTES, LAGER_LETZTES = 10000, 10029             # die 30 Testlager der Messung
LAGER = tuple(range(LAGER_ERSTES, LAGER_LETZTES + 1))
ABSTIMM_LAGER = tuple(range(20000, 20010))             # hier werden die Zufallszug-Anteile gewählt
FAMILIEN = ("P", "A")
FAMILIE_NAME = {"P": "Patrouille", "A": "Aufträge"}
MITGLIEDER = 12                                        # Verhaltensweisen je Familie
JE = 3                                                 # Fälle je Verhalten und Lager
FAELLE = MITGLIEDER * JE                               # Fälle je Lager und Familie

HORIZONT = 30                                          # Schritte; nicht gelöst = HORIZONT + 1
# Voreingestellter Fall: (Lager, Verhalten, Reaktion). Ausgesucht nach fester Regel, siehe README und tests/test_claims.py.
VORGABE = (10000, "A5", "ausweichen")
KAPPE = 100.0                                          # Kosten einer Sackgasse im Modell (in Schritten)
EPS_RASTER = (0.0, 0.3, 0.6, 0.9)                      # Raster für den Anteil der Zufallszüge
STILL_SCHRITTE = 10                                    # „Stillstand“: so viele Schritte am Ende ohne jede Bewegung

REAKTIONEN = ("warten", "ausweichen")                  # die beiden Reaktionen (Regler)
WELTEN = ("keine", "warten", "ausweichen")             # Welt und Annahme in Experiment 3
REAKTION_NAME = {"keine": "reagiert nicht", "warten": "wartet", "ausweichen": "weicht aus"}

# Eingefrorene Anteile der Zufallszüge bei wiederholter Lage (gewählt auf ABSTIMM_LAGER, nachgerechnet von tools/dar_messen.py).
# Bei bekannter Regel und richtiger Annahme zieht „mit“ nie zufällig (Anteil 0).
EPS_OHNE = {"P": {"warten": 0.9, "ausweichen": 0.3}, "A": {"warten": 0.9, "ausweichen": 0.9}}                  # ohne, Regel bekannt
EPS_LISTE_MIT = {"P": {"warten": 0.9, "ausweichen": 0.0}, "A": {"warten": 0.6, "ausweichen": 0.3}}             # mit, Regel erschlossen
EPS_LISTE_OHNE = {"P": {"warten": 0.9, "ausweichen": 0.3}, "A": {"warten": 0.9, "ausweichen": 0.9}}            # ohne, Regel erschlossen
EPS_FALSCH = {                                                                                                # Welt -> Annahme
    "P": {"keine": {"keine": 0.0, "warten": 0.6, "ausweichen": 0.6},
          "warten": {"keine": 0.9, "warten": 0.0, "ausweichen": 0.9},
          "ausweichen": {"keine": 0.3, "warten": 0.0, "ausweichen": 0.0}},
    "A": {"keine": {"keine": 0.0, "warten": 0.3, "ausweichen": 0.9},
          "warten": {"keine": 0.9, "warten": 0.0, "ausweichen": 0.9},
          "ausweichen": {"keine": 0.9, "warten": 0.0, "ausweichen": 0.0}},
}

AKTION_NAME = ("oben", "unten", "links", "rechts", "warten")

FARBE_WIR = "#0b5cc4"
FARBE_ER = "#c0392b"
FARBE_NAEHE = "rgba(192,57,43,0.16)"                   # Felder neben dem anderen
FARBE_PALETTE = "#a9793f"
FARBE_REGAL = "#6b7280"
FARBE_ZIEL = "#2F6B65"
FARBE_MIT = "#2F6B65"
FARBE_OHNE = "#c96a00"
PLANER = ("mit", "ohne")
PLANER_NAME = {"mit": "mit Reaktion im Modell", "ohne": "ohne Reaktion im Modell"}
PLANER_KURZ = {"mit": "mit", "ohne": "ohne"}
PLANER_FARBE = {"mit": FARBE_MIT, "ohne": FARBE_OHNE}
