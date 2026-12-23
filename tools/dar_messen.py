"""Erzeugt `dar_zahlen.json` (alle vorgerechneten Zahlen der Seite) oder prüft die Datei.

    python tools/dar_messen.py [--prozesse 3] [--cache ORDNER]     misst und schreibt
    python tools/dar_messen.py --check [--prozesse 3]              misst alles neu (ohne Zwischenstände) und vergleicht mit der Datei

Ablauf: (1) Abstimmlager 20000 bis 20009: Anteil der Zufallszüge bei wiederholter Lage je Lauf aus 0 / 0,3 / 0,6 / 0,9; er muss dem in
`dar_constants` eingefrorenen gleichen. (2) Testlager 10000 bis 10029 mit diesen Anteilen. Der Block `wegweiser` ist eine Kopie aus
`wda_zahlen.json` der Demo `wer-ist-der-andere-demo` (liegt sie nicht daneben, bleibt der Block der Datei stehen)."""

import argparse
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

for _n in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_n] = "1"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dar_constants as C  # noqa: E402
import dar_evaluation as E  # noqa: E402
import dar_messung as M  # noqa: E402

WDA = ROOT.parent / "wer-ist-der-andere-demo" / "wda_zahlen.json"


def _abstimmen(auftrag):
    fam, nummer, cache = auftrag
    ziel = Path(cache) / f"abst_{fam}_{nummer}.json"
    t0 = time.time()
    if not ziel.exists():
        erg = M.abstimme_lager(nummer, fam)
        ziel.write_text(json.dumps({n: {str(k): v for k, v in je.items()} for n, je in erg.items()}), encoding="utf-8")
    return f"abst {fam} {nummer}: {time.time() - t0:.0f} s"


def _messen(auftrag):
    fam, nummer, eps, cache = auftrag
    ziel = Path(cache) / f"mess_{fam}_{nummer}.json"
    t0 = time.time()
    if not ziel.exists():
        ziel.write_text(json.dumps(M.messe_lager(nummer, fam, eps)), encoding="utf-8")
    return f"mess {fam} {nummer}: {time.time() - t0:.0f} s"


def _laufe(funktion, auftraege, prozesse, t0):
    pool = Pool(prozesse) if prozesse > 1 else None
    lauf = pool.imap_unordered(funktion, auftraege) if pool else map(funktion, auftraege)
    for i, meldung in enumerate(lauf, 1):
        print(f"{i}/{len(auftraege)} ({time.time() - t0:.0f} s) {meldung}", flush=True)
    if pool:
        pool.close()
        pool.join()


def abstimmung(cache) -> dict:
    """{Familie: {Lauf: gewählter Anteil}} aus den Zwischenständen; Läufe mit richtiger Annahme bei bekannter Regel haben Anteil 0."""
    wahl = {}
    for fam in C.FAMILIEN:
        teile = [json.loads((Path(cache) / f"abst_{fam}_{n}.json").read_text(encoding="utf-8")) for n in C.ABSTIMM_LAGER]
        wahl[fam] = {name: 0.0 for name in M.LAEUFE}
        for name in M.ABZUSTIMMEN:
            wahl[fam][name] = E.waehle_eps({float(eps): [t[name][eps] for t in teile] for eps in teile[0][name]})
    return wahl


def rohdaten(cache) -> dict:
    roh = {}
    for fam in C.FAMILIEN:
        teile = [json.loads((Path(cache) / f"mess_{fam}_{n}.json").read_text(encoding="utf-8")) for n in C.LAGER]
        roh[fam] = {
            "schritte": {name: [t["schritte"][name] for t in teile] for name in M.LAEUFE},
            "still": {name: sum(t["still"][name] for t in teile) for name in teile[0]["still"]},
            "nahe": {r: sum(t["nahe"][r] for t in teile) for r in C.REAKTIONEN},
            "gezaehlt": {r: sum(t["gezaehlt"][r] for t in teile) for r in C.REAKTIONEN},
        }
    return roh


def wegweiser_block(alt=None) -> dict:
    """Kopie des Blocks `wegweiser` aus Stück 10 mit Herkunft (Demo, Commit, Prüfsumme der Quelldatei)."""
    if not WDA.exists():
        if alt is None:
            raise SystemExit(f"{WDA} fehlt: der Block `wegweiser` kann nicht kopiert werden.")
        return alt
    text = WDA.read_bytes().replace(b"\r\n", b"\n")
    quelle = json.loads(text)
    return {"demo": "wer-ist-der-andere-demo", "commit": "5aafa297354bf496ca7202edf5f4d56681b6c72e", "stand": "Commit von Stück 10 (2026-12-23)",
            "sha256_wda_zahlen": hashlib.sha256(text).hexdigest(), "werte": quelle["wegweiser"],
            "aufteilung_A": {k: quelle["ohne_liste"]["A"][k] for k in ("diff_schiebt", "diff_schiebt_nicht")}}


def baue(cache, prozesse, alt=None) -> dict:
    t0 = time.time()
    _laufe(_abstimmen, [(fam, n, cache) for n in C.ABSTIMM_LAGER for fam in C.FAMILIEN], prozesse, t0)
    wahl = abstimmung(cache)
    for fam in C.FAMILIEN:
        fest = M.eingefrorene_eps(fam)
        anders = {n: (fest[n], wahl[fam][n]) for n in M.LAEUFE if fest[n] != wahl[fam][n]}
        if anders:
            raise SystemExit(f"Gewählte Anteile {fam} weichen von dar_constants ab (fest, gewählt): {anders}")
    print("Anteile gleich den eingefrorenen.", flush=True)
    _laufe(_messen, [(fam, n, wahl[fam], cache) for n in C.LAGER for fam in C.FAMILIEN], prozesse, t0)
    roh = rohdaten(cache)
    return {
        "meta": {
            "lager": list(C.LAGER), "abstimm_lager": list(C.ABSTIMM_LAGER), "familien": list(C.FAMILIEN), "je_verhalten": C.JE,
            "horizont": C.HORIZONT, "zufalls_seed": 20261222,
            "reihenfolge": "Listen je Lauf: [Lager 10000..10029][Fall e 0..35], Verhalten j = e // 3; 31 = nicht in 30 Schritten gelöst",
        },
        "abstimmung": wahl,
        **E.auswertung(roh),
        "wegweiser": wegweiser_block(alt),
        "roh": roh,
    }


def text(daten: dict) -> str:
    """JSON mit Einrückung, Zahlenlisten auf einer Zeile."""
    roh = json.dumps(daten, ensure_ascii=False, indent=1)
    return re.sub(r"\[[\s\d,.eE+-]*?\]", lambda m: "[" + ",".join(t.strip() for t in m.group(0)[1:-1].split(",")) + "]", roh) + "\n"


def unterschiede(a, b, pfad="") -> list:
    """Abweichungen zweier JSON-Bäume; Gleitkommazahlen mit relativer Toleranz 1e-9."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return [f"{pfad}: Schlüssel {sorted(set(a) ^ set(b))}"]
        return [u for k in a for u in unterschiede(a[k], b[k], f"{pfad}.{k}")]
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{pfad}: Länge {len(a)} gegen {len(b)}"]
        return [u for i, (x, y) in enumerate(zip(a, b)) for u in unterschiede(x, y, f"{pfad}[{i}]")]
    if isinstance(a, float) or isinstance(b, float):
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9) else [f"{pfad}: {a} gegen {b}"]
    return [] if a == b else [f"{pfad}: {a} gegen {b}"]


def zahlen_pfade(daten) -> int:
    """Zahl der verglichenen Blattwerte (für die Schlusszeile)."""
    if isinstance(daten, dict):
        return sum(zahlen_pfade(v) for v in daten.values())
    if isinstance(daten, list):
        return sum(zahlen_pfade(v) for v in daten)
    return 1


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--prozesse", type=int, default=3)
    p.add_argument("--cache", default=None, help="Ordner für Zwischenstände (nicht bei --check)")
    args = p.parse_args()
    t0 = time.time()
    alt = E.lade() if E.ZAHLEN.exists() else None
    with tempfile.TemporaryDirectory() as tmp:
        cache = tmp if args.check or not args.cache else args.cache
        Path(cache).mkdir(parents=True, exist_ok=True)
        daten = baue(cache, max(1, args.prozesse), alt["wegweiser"] if alt else None)
    neu = text(daten)
    if args.check:
        abweichungen = unterschiede(alt, json.loads(neu))
        for u in abweichungen[:20]:
            print("ABWEICHUNG", u)
        print(f"GESAMT: {zahlen_pfade(alt)} Werte verglichen, {len(abweichungen)} Abweichungen ({time.time() - t0:.0f} s)")
        return 1 if abweichungen else 0
    E.ZAHLEN.write_text(neu, encoding="utf-8", newline="\n")
    print(f"geschrieben: {E.ZAHLEN} ({len(neu) / 1024:.0f} KB, {time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
