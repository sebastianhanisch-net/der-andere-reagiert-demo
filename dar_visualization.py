"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Die zwei Lager im Experiment „Ein Lauf“ sind eine Figur mit einem Schieber (Schritt für Schritt); alles ist in Feldkoordinaten gezeichnet. Fest (als
Spuren): Raster, Regale, Stellplätze; bewegt (als Formen je Bild): die Felder neben dem anderen, Paletten, Stapler, Ring."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import dar_constants as C
import dar_evaluation as E


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


# ------------------------------------------------------------ Ein Lauf

def karte_von(welt, stationen) -> dict:
    """Das Feste eines Lagers für die Abbildung; `stationen` = Nummern (1 bis 3) der Stationen, die das Verhalten anfährt."""
    return {"breite": welt.lager.w, "hoehe": welt.lager.h, "regale": set(welt.lager.regale), "ziele": set(welt.lager.ziele),
            "stationen": [(i, welt.frei[welt.stationen[i - 1]]) for i in stationen]}


def nachbarfelder(karte: dict, f: int) -> list:
    """Felder neben Feld f (oben, unten, links, rechts) ohne Rand und Regale."""
    breite, hoehe = karte["breite"], karte["hoehe"]
    z, s = divmod(f, breite)
    erg = []
    for dz, ds in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        zz, ss = z + dz, s + ds
        if 0 <= zz < hoehe and 0 <= ss < breite and zz * breite + ss not in karte["regale"]:
            erg.append(zz * breite + ss)
    return erg


def bild_zustand(lauf, t: int) -> dict:
    """Was die Abbildung nach t Schritten zeigt: Paletten, wir, er, seine erwartete Stelle, der Schritt und ob gelöst."""
    paletten, wir, er = lauf.start
    erwartet, zug = None, None
    n = min(t, len(lauf.zuege))
    if n:
        zug = lauf.zuege[n - 1]
        paletten, wir = zug.paletten_danach, zug.wir
        er = zug.er_vorher if zug.er_danach is None else zug.er_danach
        erwartet = zug.er_erwartet if t <= len(lauf.zuege) else None
    return {"paletten": paletten, "wir": wir, "er": er, "erwartet": erwartet, "zug": zug, "geloest": lauf.schritte <= t}


def reaktion_text(zug, regel: str) -> str:
    """Zeile der Bildunterschrift, wenn er in diesem Schritt reagiert."""
    if not zug.reagiert:
        return ""
    if regel == "warten":
        return "er wartet"
    if zug.er_danach == zug.er_vorher:
        return "er kann nicht ausweichen"
    return "er weicht aus (auch im Pausenschritt)" if zug.pausenschritt else "er weicht aus"


def _achsen(k: int) -> tuple:
    return ("x", "y") if k == 0 else (f"x{k + 1}", f"y{k + 1}")


def _ecken(f: int, breite: int, rand: float = 0.0) -> tuple:
    z, s = divmod(f, breite)
    return s - 0.5 + rand, s + 0.5 - rand, z - 0.5 + rand, z + 0.5 - rand


def _vielecke(felder, breite: int, rand: float = 0.0) -> tuple:
    """Rechtecke als eine Linienfolge (durch None getrennt), damit ein Trace alle zeichnet."""
    xs, ys = [], []
    for f in sorted(felder):
        x0, x1, y0, y1 = _ecken(f, breite, rand)
        xs += [x0, x1, x1, x0, x0, None]
        ys += [y0, y0, y1, y1, y0, None]
    return xs, ys


def _lagerspuren(k: int, karte: dict) -> list:
    breite, hoehe = karte["breite"], karte["hoehe"]
    xr, yr = _achsen(k)
    gemeinsam = dict(type="scatter", xaxis=xr, yaxis=yr, hoverinfo="skip", showlegend=False)
    x, y = _vielecke(range(breite * hoehe), breite)
    spuren = [dict(gemeinsam, x=x, y=y, mode="lines", line=dict(color="rgba(128,128,128,0.45)", width=1))]
    x, y = _vielecke(karte["regale"], breite)
    spuren.append(dict(gemeinsam, x=x, y=y, mode="lines", fill="toself", fillcolor=C.FARBE_REGAL, line=dict(width=0)))
    x, y = _vielecke(karte["ziele"], breite, 0.06)
    spuren.append(dict(gemeinsam, x=x, y=y, mode="lines", line=dict(color=C.FARBE_ZIEL, width=2, dash="dash")))
    if karte["stationen"]:
        spuren.append(dict(gemeinsam, mode="text", text=[f"S{n}" for n, _ in karte["stationen"]], textfont=dict(size=10, color="#6b7280"),
                           x=[f % breite for _, f in karte["stationen"]], y=[f // breite - 0.34 for _, f in karte["stationen"]]))
    return spuren


def _bewegte_formen(k: int, karte: dict, zustand: dict) -> list:
    breite, ziele = karte["breite"], karte["ziele"]
    xr, yr = _achsen(k)

    def kreis(f, radius, **stil):
        z, s = divmod(f, breite)
        return dict(type="circle", xref=xr, yref=yr, x0=s - radius, x1=s + radius, y0=z - radius, y1=z + radius, **stil)

    def kasten(f, rand, **stil):
        x0, x1, y0, y1 = _ecken(f, breite, rand)
        return dict(type="rect", xref=xr, yref=yr, x0=x0, x1=x1, y0=y0, y1=y1, **stil)

    formen = [kasten(f, 0.04, fillcolor=C.FARBE_NAEHE, line=dict(width=0)) for f in nachbarfelder(karte, zustand["er"])]
    for f in zustand["paletten"]:
        formen.append(kasten(f, 0.17, fillcolor=C.FARBE_PALETTE,
                             line=dict(color=C.FARBE_ZIEL if f in ziele else "#5c3d18", width=3 if f in ziele else 1)))
    formen.append(kreis(zustand["wir"], 0.3, fillcolor=C.FARBE_WIR, line=dict(color="white", width=1)))
    formen.append(kreis(zustand["er"], 0.3, fillcolor=C.FARBE_ER, line=dict(color="white", width=1)))
    if zustand["erwartet"] is not None:
        formen.append(kreis(zustand["erwartet"], 0.44, fillcolor="rgba(0,0,0,0)", line=dict(color=C.FARBE_ER, width=3, dash="dot")))
    return formen


def _beschriftung(k: int, f: int, breite: int, text: str) -> dict:
    z, s = divmod(f, breite)
    xr, yr = _achsen(k)
    return dict(x=s, y=z, xref=xr, yref=yr, text=text, showarrow=False, font=dict(color="white", size=11))


MITTE = (0.235, 0.765)          # Mitte der zwei Lager in Papierkoordinaten (make_subplots mit Abstand 0,06)


def _titel(k: int, art: str, lauf) -> dict:
    ergebnis = f"gelöst in {E.in_schritten(lauf.schritte)}" if lauf.geloest() else f"nicht in {C.HORIZONT} Schritten gelöst"
    return dict(x=MITTE[k], y=1.0, xref="paper", yref="paper", xanchor="center", yanchor="bottom",
                text=f"<b>{C.PLANER_NAME[art]}</b><br>{ergebnis}", showarrow=False, font=dict(size=13, color=C.PLANER_FARBE[art]))


ZUSATZ = {"modell": "", "zufall": "Lage wiederholt: Zufallszug", "sackgasse": "laut Modell kein Weg: als stünde er"}


def _fusszeile(k: int, zustand: dict, regel: str) -> dict:
    zug = zustand["zug"]
    if zug is None:
        zeilen = ["Start"]
    else:
        zeilen = [f"Schritt {zug.nummer}: wir {C.AKTION_NAME[zug.aktion]}", ZUSATZ[zug.grund], reaktion_text(zug, regel)]
    if zustand["geloest"]:
        zeilen.append("<b>gelöst</b>")
    return dict(x=MITTE[k], y=0.0, xref="paper", yref="paper", xanchor="center", yanchor="top", text="<br>".join(z for z in zeilen if z),
                showarrow=False, font=dict(size=12), align="center")


def _rahmen(karte: dict, laeufe: dict, regel: str, t: int) -> tuple:
    formen, texte = [], []
    breite = karte["breite"]
    for k, art in enumerate(C.PLANER):
        lauf = laeufe[art]
        z = bild_zustand(lauf, t)
        formen += _bewegte_formen(k, karte, z)
        texte.append(_beschriftung(k, z["wir"], breite, "wir"))
        texte.append(_beschriftung(k, z["er"], breite, "er"))
        texte.append(_titel(k, art, lauf))
        texte.append(_fusszeile(k, z, regel))
    return formen, texte


def schritte_im_bild(laeufe: dict) -> int:
    return max(min(lauf.schritte, C.HORIZONT) for lauf in laeufe.values())


def build_lauf(karte: dict, laeufe: dict, regel: str, validieren: bool = False):
    """Die zwei Lager nebeneinander mit Schieber über die ganze Breite und dem Abspielknopf darunter."""
    grund = make_subplots(rows=1, cols=2, horizontal_spacing=0.06)
    for k in range(2):
        xr, _ = _achsen(k)
        grund.update_xaxes(visible=False, fixedrange=True, row=1, col=k + 1)
        grund.update_yaxes(visible=False, fixedrange=True, autorange="reversed", scaleanchor=xr, row=1, col=k + 1)
    daten = grund.to_dict()
    ende = schritte_im_bild(laeufe)
    rahmen = [_rahmen(karte, laeufe, regel, t) for t in range(ende + 1)]
    daten["data"] = [spur for k in range(2) for spur in _lagerspuren(k, karte)]
    daten["frames"] = [dict(name=str(t), layout=dict(shapes=formen, annotations=texte)) for t, (formen, texte) in enumerate(rahmen)]
    daten["layout"].update(
        shapes=rahmen[0][0], annotations=rahmen[0][1], height=630, margin=dict(l=5, r=5, t=55, b=260), plot_bgcolor="rgba(0,0,0,0)",
        sliders=[dict(active=0, x=0.0, len=1.0, y=-0.28, currentvalue=dict(prefix="nach Schritt ", font=dict(size=13)),
                      steps=[dict(label=str(t), method="animate",
                                  args=[[str(t)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                             for t in range(ende + 1)])],
        updatemenus=[dict(type="buttons", showactive=False, x=0.0, y=-0.66, xanchor="left", yanchor="top", direction="right",
                          buttons=[dict(label="▶ Abspielen", method="animate",
                                        args=[None, dict(mode="immediate", fromcurrent=True, frame=dict(duration=700, redraw=True),
                                                         transition=dict(duration=0))])])])
    # Ohne Prüfung jedes Eintrags geht der Aufbau bei bis zu 31 Bildern deutlich schneller; der Test baut mit Prüfung nach.
    return go.Figure(daten, _validate=validieren)


# ------------------------------------------------------------ Vorgerechnete Experimente

def build_viele(z: dict, klein: bool = False):
    """Zwei Balken (mit, ohne) mit Standardfehler; `z` = reaktion[fam][regel][variante]."""
    fig = go.Figure(go.Bar(
        x=[C.PLANER_NAME[a] for a in C.PLANER], y=[z[a]["wert"] for a in C.PLANER],
        error_y=dict(type="data", array=[z[a]["se"] for a in C.PLANER], color="#555"), marker_color=[C.PLANER_FARBE[a] for a in C.PLANER],
        text=[f"{E.zahl(z[a]['wert'])} %" for a in C.PLANER], textposition="inside", hovertemplate="%{x}: %{y:.1f} %<extra></extra>"))
    fig.update_yaxes(title_text="gelöst in 30 Schritten (%)" if not klein else "gelöst (%)", range=[0, 105])
    fig.update_layout(height=230 if klein else 340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False, plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)
