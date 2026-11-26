#!/usr/bin/env python3
"""Aggiorna le righe dei file elencati nelle tabelle delle guide.

Due tabelle della guida dello sviluppatore danno le righe di file dell'app:
le guide Markdown che il progetto porta con se'
(sviluppatore/09-riferimento/03-guide.tex) e le suite di prova
(sviluppatore/08-qualita/01-prove.tex). Questo script legge ogni riga delle
due tabelle (\\file{NOME} & \\num{N}), trova il file nel repository dell'app
e riscrive N con le righe di oggi (come ``wc -l``).

Uso:
    python3 strumenti/conta-righe.py PERCORSO_APP            # controlla
    python3 strumenti/conta-righe.py PERCORSO_APP --correggi # riscrive

Esce con 1 se una riga e' cambiata (senza --correggi) o se un file di una
tabella non c'e' piu' nel repository dell'app.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

GUIDA = Path(__file__).resolve().parent.parent / "sviluppatore"

# La tabella, e le cartelle in cui cercare un nome scritto senza la cartella.
TABELLE = {
    GUIDA / "09-riferimento" / "03-guide.tex": ("", "strategies/", "regime/", "dashboard/", "build/"),
    GUIDA / "08-qualita" / "01-prove.tex": ("tests/",),
}

# \file{GUIDE\_STRATEGIE\_CUSTOM.md} & \num{2309}; un nome lungo puo' essere
# spezzato in due \file{} (\file{prova\_codice\_}\allowbreak\mbox{\file{marketplace.py}})
RIGA = re.compile(r"\\file\{(?P<a>[^}]+)\}(?:\\allowbreak\\mbox\{\\file\{(?P<b>[^}]+)\}\})?"
                  r"\s*&\s*\\num\{(?P<n>\d+)\}")


def percorso_nel_repository(app: Path, nome_tex: str, cartelle) -> Path | None:
    """Il file dell'app per il nome scritto nella tabella, o None."""
    nome = nome_tex.replace("\\_", "_")
    candidati = [nome, "regime/" + nome] if "/" in nome else [c + nome for c in cartelle]
    for rel in candidati:
        f = app / rel
        if f.is_file():
            return f
    return None


def righe(f: Path) -> int:
    """Come ``wc -l``: i caratteri di fine riga."""
    return f.read_bytes().count(b"\n")


def aggiorna(tabella: Path, cartelle, app: Path, correggi: bool) -> tuple:
    testo = tabella.read_text(encoding="utf-8")
    cambiate, assenti = [], []

    def sostituisci(m: re.Match) -> str:
        nome = m.group("a") + (m.group("b") or "")
        f = percorso_nel_repository(app, nome, cartelle)
        if f is None:
            assenti.append(nome)
            return m.group(0)
        n = righe(f)
        if n != int(m.group("n")):
            cambiate.append((nome, int(m.group("n")), n))
        return m.group(0)[:m.start("n") - m.start(0)] + str(n) + m.group(0)[m.end("n") - m.start(0):]

    nuovo = RIGA.sub(sostituisci, testo)
    if correggi and nuovo != testo:
        tabella.write_text(nuovo, encoding="utf-8")
    return cambiate, assenti


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("app", type=Path, help="radice del repository dell'app")
    ap.add_argument("--correggi", action="store_true", help="riscrive le tabelle")
    a = ap.parse_args()
    app = a.app.resolve()
    esito = 0
    for tabella, cartelle in TABELLE.items():
        cambiate, assenti = aggiorna(tabella, cartelle, app, a.correggi)
        for nome, prima, ora in cambiate:
            print(f"CAMBIATO  {tabella.name}: {nome}: {prima} -> {ora}")
        for nome in assenti:
            print(f"ASSENTE   {tabella.name}: {nome}")
        if a.correggi and cambiate:
            print(f"riscritta {tabella.name}: {len(cambiate)} righe")
        if assenti or (cambiate and not a.correggi):
            esito = 1
    return esito


if __name__ == "__main__":
    sys.exit(main())
