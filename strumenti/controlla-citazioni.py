#!/usr/bin/env python3
"""Controlla che il codice citato nelle guide ci sia ancora, e dove.

PERCHE' SERVE
Le guide citano il codice dell'app con l'ambiente `codiceInterno`, il cui
terzo argomento dice da dove viene il pezzo: «strategies/registry.py:106».
Il codice cambia — un file si divide, una funzione si sposta di venti righe —
e la citazione resta com'era: il lettore apre il file alla riga indicata e
trova un'altra cosa. LaTeX non se ne accorge, e nemmeno chi rilegge il PDF.

Qui ogni blocco si cerca nel file che cita, riga per riga (gli spazi in testa
non contano: un pezzo rientrato di piu' o di meno resta lo stesso codice).

    OK          il pezzo c'e', alla riga citata
    SPOSTATO    c'e' tutto, a un'altra riga (--correggi aggiorna il numero)
    CAMBIATO    ci sono solo alcune righe: il pezzo va riletto a mano
    ASSENTE     nessuna riga del pezzo nel file
    SENZA FILE  il file citato non c'e' nel repository dell'app: o e' sparito,
                o e' un esempio da scrivere (una metrica, una fonte, le note
                di una versione). Si guarda a mano, e non fa fallire il controllo

Le righe «...» (o «# [...]») di un pezzo sono tagli voluti e non si cercano; una riga
accorciata con «...» al suo interno («if a or ...:», «g.user = {...}») vale
per la riga del file che comincia con la parte prima dei puntini; una nota
dell'autore in coda («# <-- ...») non si cerca; le lettere accentate del file
valgono come quelle senza accento, perché i blocchi sono in ASCII. I blocchi
«console» (comandi e uscite) non si controllano.

USO
    python3 strumenti/controlla-citazioni.py PERCORSO_APP [--correggi] [file.tex ...]
"""
from __future__ import annotations

import pathlib
import re
import sys
import unicodedata

RADICE = pathlib.Path(__file__).resolve().parent.parent
CARTELLE = ("sviluppatore", "rilascio", "user")
INIZIO = "\\begin{codiceInterno}"
FINE = "\\end{codiceInterno}"
TAGLIO = re.compile(r"^\s*(#\s*)?(\.\.\.|…|\[\.\.\.\]|\[…\])\s*$")
NOTA = re.compile(r"\s+#\s*<--.*$")
PUNTINI = re.compile(r"\.\.\.|…")
# I linguaggi dei pezzi presi da un file: un blocco «console» e' un comando da
# scrivere o la sua uscita, e il file che nomina e' il programma, non la fonte.
CODICE = {"python", "html", "json", "sql", "testo"}


def gruppi(testo: str, i: int, n: int):
    """Gli n argomenti fra graffe che cominciano a i: ([valori], fine)."""
    out = []
    for _ in range(n):
        while testo[i] in " \t":
            i += 1
        assert testo[i] == "{", testo[i:i + 30]
        livello, j = 0, i
        while True:
            c = testo[j]
            if c == "\\":
                j += 2
                continue
            if c == "{":
                livello += 1
            elif c == "}":
                livello -= 1
                if livello == 0:
                    break
            j += 1
        out.append(testo[i + 1:j])
        i = j + 1
    return out, i


def blocchi(percorso: pathlib.Path):
    testo = percorso.read_text(encoding="utf-8")
    i = 0
    while True:
        k = testo.find(INIZIO, i)
        if k < 0:
            return
        (lingua, titolo, rif), fine_arg = gruppi(testo, k + len(INIZIO), 3)
        a_capo = testo.index("\n", fine_arg) + 1
        z = testo.index(FINE, a_capo)
        corpo = testo[a_capo:z].rstrip("\n").split("\n")
        riga_tex = testo.count("\n", 0, k) + 1
        yield {"tex": percorso, "riga_tex": riga_tex, "rif": rif, "corpo": corpo, "lingua": lingua,
               "pos_rif": (fine_arg - len(rif) - 1, fine_arg - 1)}
        i = z + len(FINE)


def senza_escape(s: str) -> str:
    return re.sub(r"\\([_#&%$])", r"\1", s)


# I segni che la traslitterazione delle guide scrive con un equivalente ASCII.
_EQUIVALENTI = str.maketrans({"─": "-", "—": "-", "–": "-", "«": '"', "»": '"',
                              "’": "'", "‘": "'", "“": '"', "”": '"', "…": "..."})


def ascii(s: str) -> str:
    """I blocchi di codice delle guide sono in ASCII: «Naïve» vi si scrive
    «Naive», un filetto «──» «--». Si confrontano le righe ridotte allo
    stesso modo."""
    s = s.translate(_EQUIVALENTI)
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


def riga_citata(r: str) -> str:
    """La riga come si cerca: senza spazi in testa e senza la nota in coda."""
    return ascii(NOTA.sub("", r)).strip()


def uguale(citata: str, del_file: str) -> bool:
    """La riga citata e' questa riga del file? Con i puntini, basta l'inizio."""
    if citata == del_file:
        return True
    m = PUNTINI.search(citata)
    return bool(m) and m.start() > 0 and del_file.startswith(citata[:m.start()].rstrip())


def cerca(righe_file: list, corpo: list):
    """(riga migliore 1-based, righe trovate, righe cercate)."""
    cercate = [riga_citata(r) for r in corpo if r.strip() and not TAGLIO.match(r)]
    cercate = [c for c in cercate if c]
    if not cercate:
        return None, 0, 0
    pulite = [ascii(r).strip() for r in righe_file]
    migliore = (None, 0)
    for s, r in enumerate(pulite):
        if not uguale(cercate[0], r):
            continue
        # le righe del pezzo in ordine, dalla prima: un taglio salta avanti
        j, trovate = s, 0
        for c in cercate:
            k = j
            while k < len(pulite) and k < j + 40 and not uguale(c, pulite[k]):
                k += 1
            if k < len(pulite) and uguale(c, pulite[k]):
                trovate += 1
                j = k + 1
        if trovate > migliore[1]:
            migliore = (s + 1, trovate)
    if migliore[0] is None:
        presenti = sum(1 for c in cercate if any(uguale(c, r) for r in pulite))
        return None, presenti, len(cercate)
    return migliore[0], migliore[1], len(cercate)


def main() -> int:
    argomenti = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not argomenti:
        print(__doc__)
        return 2
    app = pathlib.Path(argomenti[0]).resolve()
    correggi = "--correggi" in sys.argv
    files = [pathlib.Path(a).resolve() for a in argomenti[1:]] or sorted(
        p for c in CARTELLE for p in (RADICE / c).rglob("*.tex"))
    conti: dict = {}
    correzioni: dict = {}
    for f in files:
        for b in blocchi(f):
            if b["lingua"] not in CODICE:
                continue            # comandi e uscite: non sono pezzi del file
            rif = senza_escape(b["rif"]).strip()
            if not rif or rif.endswith("/") or ":" not in rif and "." not in pathlib.Path(rif).name:
                continue
            nome, _, riga = rif.partition(":")
            file_app = app / nome
            dove = f"{f.relative_to(RADICE)}:{b['riga_tex']}"
            if not file_app.is_file():
                esito, nota = "SENZA FILE", nome
            else:
                righe = file_app.read_text(encoding="utf-8", errors="replace").split("\n")
                trovata, n, tot = cerca(righe, b["corpo"])
                if tot == 0:
                    continue
                if n == tot and (not riga or (riga.isdigit() and int(riga) == trovata)):
                    esito, nota = "OK", ""
                elif n == tot:
                    esito, nota = "SPOSTATO", f"{nome}:{riga} -> {nome}:{trovata}"
                    if riga:
                        correzioni.setdefault(f, []).append((b, trovata))
                elif n:
                    esito, nota = "CAMBIATO", f"{nome}:{riga or '-'}: {n} di {tot} righe (vicino alla riga {trovata})"
                else:
                    esito, nota = "ASSENTE", f"{nome}:{riga or '-'}"
            conti[esito] = conti.get(esito, 0) + 1
            if esito != "OK":
                print(f"{esito:10} {dove:48} {nota}")
    if correggi:
        for f, voci in correzioni.items():
            testo = f.read_text(encoding="utf-8")
            # dal fondo, per non spostare le posizioni dei blocchi prima
            for b, nuova in sorted(voci, key=lambda x: -x[0]["pos_rif"][0]):
                a, z = b["pos_rif"]
                vecchio = testo[a:z]
                testo = testo[:a] + re.sub(r":\d+$", f":{nuova}", vecchio) + testo[z:]
            f.write_text(testo, encoding="utf-8")
        print(f"corretti {sum(len(v) for v in correzioni.values())} numeri di riga")
    print("  " + ", ".join(f"{k}: {v}" for k, v in sorted(conti.items())))
    return 0 if set(conti) <= {"OK", "SENZA FILE"} else 1


if __name__ == "__main__":
    sys.exit(main())
