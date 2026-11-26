#!/usr/bin/env python3
"""Le guide degli artefatti in PDF, generate dai Markdown dell'app.

PERCHE' ESISTE
I Markdown dell'app (strategies/GUIDE_STRATEGIE_CUSTOM.md, overlays/…,
weights/…, metrics/…) sono quello che l'agente legge prima di scrivere un
artefatto, e chi lo scrive a mano legge le stesse pagine. I PDF ne sono la
versione da leggere: stesso testo, impaginato come le altre guide. Scritti a
mano, alla terza modifica del Markdown direbbero un'altra cosa.

USO (dalla radice di questo repository)
    python3 strumenti/genera-guide.py APP              riscrive i .tex
    python3 strumenti/genera-guide.py APP --controlla  esce con 1 se un .tex
                                                       non e' più quello che
                                                       il Markdown darebbe
    make guide-md APP=…     la prima
    make citazioni APP=…    comprende la seconda
    make guide              compila i quattro PDF (serve solo TeX)

Scrive artefatti/<fonte>.tex per ogni Markdown e guide-<artefatto>.tex per
ogni PDF; quali Markdown in quale PDF lo dice strumenti/md_latex/guide.py.

Serve markdown-it-py:   pip install markdown-it-py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from md_latex.documento import converti, file_principale
    from md_latex.guide import GUIDE_PDF
    from md_latex.testo import CarattereSconosciuto
except ModuleNotFoundError as e:                       # markdown-it-py manca
    sys.exit(f"      {e}: serve markdown-it-py (pip install markdown-it-py)")

RADICE = Path(__file__).resolve().parent.parent


def _attesi(app: Path) -> tuple[dict[Path, str], list[str]]:
    """Ogni file da generare con il suo contenuto, e gli avvisi."""
    file: dict[Path, str] = {}
    avvisi: list[str] = []
    for guida in GUIDE_PDF:
        file[RADICE / f"{guida.nome}.tex"] = file_principale(guida)
        for fonte in guida.fonti:
            md = app / fonte.percorso
            if not md.is_file():
                raise SystemExit(f"      manca {md}: APP e' la radice dell'app?")
            try:
                conv = converti(md.read_text(encoding="utf-8"), fonte)
            except (CarattereSconosciuto, ValueError) as e:
                raise SystemExit(f"      {fonte.percorso}: {e}") from None
            file[RADICE / "artefatti" / f"{fonte.nome}.tex"] = conv.tex
            avvisi += [f"{fonte.percorso}, {a}" for a in conv.avvisi]
    return file, avvisi


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("app", type=Path, help="la radice del repository dell'app")
    parser.add_argument("--controlla", action="store_true",
                        help="non scrive: dice se i .tex sono indietro")
    args = parser.parse_args()

    file, avvisi = _attesi(args.app.resolve())
    for a in avvisi:
        print(f"      avviso: {a}")

    if args.controlla:
        indietro = [p for p, testo in file.items()
                    if not p.is_file() or p.read_text(encoding="utf-8") != testo]
        for p in indietro:
            print(f"      INDIETRO  {p.relative_to(RADICE)}")
        if indietro:
            print("      rigenera con: make guide-md APP=…, poi make guide")
            return 1
        print(f"      a posto: {len(file)} file corrispondono ai Markdown")
        return 0

    (RADICE / "artefatti").mkdir(exist_ok=True)
    cambiati = 0
    for p, testo in file.items():
        if not p.is_file() or p.read_text(encoding="utf-8") != testo:
            p.write_text(testo, encoding="utf-8")
            cambiati += 1
            print(f"      scritto   {p.relative_to(RADICE)}")
    print(f"      {cambiati} file riscritti su {len(file)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
