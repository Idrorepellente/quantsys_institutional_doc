#!/usr/bin/env python3
"""Genera la sezione «La mappa dei pacchetti» del riferimento.

Ogni pacchetto dell'app dice in testa al suo __init__.py quali moduli ha e che cosa fanno
(tests/prova_strati.py, nell'app, controlla che ci siano tutti). Qui quelle mappe si leggono
e diventano tabelle: chi cambia una mappa cambia il codice, non la guida.

USO
    python3 strumenti/genera-mappa.py /percorso/dell/app

Scrive:  sviluppatore/09-riferimento/mappa-generata.tex
"""
from __future__ import annotations

import ast
import pathlib
import re
import sys

# Che cosa si mostra, dal motore alla pagina. Un file al posto di una cartella: la sua mappa
# e' nel docstring del modulo.
PACCHETTI = (
    ("Le barre", "data/barre"),
    ("Il motore", "backtest/engine.py"),
    ("I passi di una barra", "backtest/barra"),
    ("Le corse", "execution"),
    ("I passi di «Run backtest»", "execution/walkforward"),
    ("I risultati", "reporting"),
    ("Il live", "live"),
    ("I broker", "live/brokers"),
    ("La genetica", "genetic"),
    ("Il codice degli artefatti", "adapters"),
    ("L'agente", "dashboard/agente"),
    ("Le prove dell'agente", "dashboard/agente/verifiche"),
    ("L'agente con un obiettivo", "dashboard/obiettivo"),
    ("Lo Studio", "dashboard/studio"),
    ("La sezione Genetics", "dashboard/genetica"),
    ("I runner", "dashboard/runner"),
    ("Le rotte della Community", "dashboard/community"),
    ("Il marketplace", "dashboard/marketplace"),
    ("Asset universe", "dashboard/universo"),
)
VOCE = re.compile(r"^ {2,4}([a-z][\w]*(?:\.py|/)?(?:, [a-z][\w]*(?:\.py|/)?)*) {1,}(?= |\S)\s*(\S.*)$")
# «/marketplace      la pagina»: prima gli indirizzi, poi che cosa sono
INDIRIZZI = re.compile(r"^((?:\.\.\.)?/\S*(?:, (?:\.\.\.)?/\S+)*) {2,}(?=\S)")
TITOLO = re.compile(r"^(?! )(.*\S):$")
ACUTI = {"che", "ne", "se", "te", "fe", "ventitre", "finche", "perche", "poiche", "cosicche", "purche"}


def accenti(t: str) -> str:
    """I docstring sono scritti in ASCII («perche'»): nella guida gli accenti sono accenti."""
    def cambia(m: re.Match) -> str:
        parola, vocale = m[1], m[2]
        if parola.lower() + vocale == "po":
            return m[0]
        intera = (parola + vocale).lower()
        acuto = vocale in "eE" and (intera in ACUTI or intera.endswith("che"))
        tabella = {"a": "à", "e": "é" if acuto else "è", "i": "ì", "o": "ò", "u": "ù", "E": "È", "A": "À"}
        return parola + tabella.get(vocale, vocale + "'")
    return re.sub(r"\b(\w*)([aeiouAE])'(?=[\s.,;:!?)»]|$)", cambia, t)


def esc(t: str) -> str:
    for a, b in (("\\", r"\textbackslash{}"), ("{", r"\{"), ("}", r"\}"), ("_", r"\_"), ("&", r"\&"),
                 ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("^", r"\textasciicircum{}"),
                 ("~", r"\textasciitilde{}")):
        t = t.replace(a, b)
    return t


def spezzabile(t: str) -> str:
    return esc(t).replace("/", r"/\allowbreak{}").replace(r"\_", r"\_\allowbreak{}")


def testo(t: str) -> str:
    """Il testo di una voce: i percorsi e i nomi di codice in carattere da codice."""
    t = " ".join(t.split())
    pezzi = re.split(r"(``[^`]+``|:\w+:`[^`]+`|(?<!\w)/[\w/*<>.-]+|\.\.\./[\w/<>*.-]+|\b[\w/]+\.(?:py|json|jsonl|parquet|js)\b)", t)
    fuori = []
    for p in pezzi:
        nudo = re.sub(r"^:\w+:", "", p).strip("`") if p else p
        if p and (p != nudo or re.fullmatch(r"(?:\.\.\.)?/[\w/*<>.-]+|[\w/]+\.(?:py|json|jsonl|parquet|js)", p)):
            fuori.append(r"{\ttfamily\footnotesize " + spezzabile(nudo) + "}")
        else:
            fuori.append(esc(accenti(p)))
    return "".join(fuori)


def leggi(percorso: pathlib.Path) -> list:
    """[(titolo del gruppo o "", [(nome, che cosa fa)])] di un docstring."""
    doc = ast.get_docstring(ast.parse(percorso.read_text(encoding="utf-8"))) or ""
    gruppi, titolo, voci, colonna = [], "", [], 0
    for riga in doc.split("\n") + [""]:
        if voci and riga.startswith(" " * max(colonna - 2, 6)) and riga.strip():
            voci[-1][1] += " " + riga.strip()              # la voce va a capo
            continue
        m = VOCE.match(riga)
        if m and re.match(r"^ {2,4}\S+(?:, \S+)* {2,}", riga) or (m and voci and len(m[1]) > 14):
            voci.append([m[1], INDIRIZZI.sub(r"\1: ", m[2])])
            colonna = riga.index(m[2], len(m[1]))
            continue
        t = TITOLO.match(riga)
        if riga.strip() and voci:
            gruppi.append((titolo, voci)); voci, titolo = [], ""
        if t:
            titolo = t[1].split(". ")[-1]
        elif riga.strip():
            titolo = ""
    if voci:
        gruppi.append((titolo, voci))
    return gruppi


def tabella(gruppi: list) -> list:
    fuori = [r"\begin{longtable}{@{}L{42mm}L{98mm}@{}}", r"\toprule", r"\endfirsthead", r"\toprule",
             r"\endhead"]
    n = 0
    for titolo, voci in gruppi:
        if titolo and len(gruppi) > 1:
            if n:
                fuori.append(r"\addlinespace")
            fuori.append(r"\multicolumn{2}{@{}l}{\textit{\small " + esc(accenti(titolo)) + r"}}\\[2pt]")
            n = 0
        for nome, che in voci:
            fuori.append((r"\rigaTenue " if n % 2 == 0 else "")
                         + r"{\ttfamily\footnotesize " + spezzabile(nome).replace(", ", r", \allowbreak{}")
                         + "} & {\\small " + testo(che) + r"} \\")
            n += 1
    return fuori + [r"\bottomrule", r"\end{longtable}", ""]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    app = pathlib.Path(sys.argv[1]).resolve()
    qui = pathlib.Path(__file__).resolve().parent.parent
    out = ["% " + "=" * 75, "%  GENERATO DA strumenti/genera-mappa.py --- non modificare a mano.",
           "%  Per aggiornarlo:  python3 strumenti/genera-mappa.py /percorso/dell/app", "% " + "=" * 75, ""]
    totale = 0
    for titolo, dove in PACCHETTI:
        f = app / dove if dove.endswith(".py") else app / dove / "__init__.py"
        gruppi = leggi(f)
        voci = sum(len(v) for _t, v in gruppi)
        if not voci:
            print(f"      {dove}: nessuna mappa in {f}", file=sys.stderr)
            return 1
        totale += voci
        cartella = dove if dove.endswith(".py") else dove + "/"
        out.append(rf"\subsection{{{esc(titolo)} --- \texorpdfstring{{\file{{{esc(cartella)}}}}}{{{esc(cartella)}}}}}")
        out += tabella(gruppi)
    dest = qui / "sviluppatore" / "09-riferimento" / "mappa-generata.tex"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"      {totale} moduli in {len(PACCHETTI)} pacchetti -> {dest.relative_to(qui)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
