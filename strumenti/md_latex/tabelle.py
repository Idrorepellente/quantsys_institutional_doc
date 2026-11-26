"""Le tabelle del Markdown, composte come quelle delle guide.

Filetti di booktabs, intestazione in grassetto, righe alternate tenui
(\\rigaTenue), testo in corpo piccolo. Due forme:

- nel corpo del testo, longtable: una tabella lunga continua alla pagina
  dopo, con l'intestazione ripetuta;
- dentro un riquadro o un elenco, tabular: longtable non puo' stare in una
  scatola, e lì le tabelle sono comunque corte.

LE LARGHEZZE. Una tabella che sta in una riga di testo prende le colonne
della sua misura; una più larga riempie la giustezza, con colonne
proporzionali al contenuto più lungo di ciascuna (entro un minimo e un
massimo, così una cella lunghissima non schiaccia le altre).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from markdown_it.token import Token

from .inline import SOGLIA_TABELLA, ContestoInLinea, rendi

# Una tabella la cui riga più lunga sta in questi caratteri ha colonne
# naturali, senza a capo nelle celle (corpo small, giustezza delle guide).
_CARATTERI_IN_UNA_RIGA = 78
_PESO_MINIMO, _PESO_MASSIMO = 6, 48

# Per la larghezza minima di una colonna: la sua parola più lunga deve starci
# intera. Giustezza delle guide 158 mm (A4 meno i margini di
# comune/preambolo.tex), un carattere small in grassetto fino a 2 mm, più i due
# \tabcolsep (12 pt, 4,2 mm).
_GIUSTEZZA_MM, _CARATTERE_MM, _MARGINI_MM = 158.0, 2.0, 4.2
_GRASSETTO = 1.25


@dataclass
class Tabella:
    """Una tabella letta dal Markdown: celle come sequenze in linea."""

    intestazione: list[list[Token]]
    righe: list[list[list[Token]]]
    allineamenti: list[str]           # «l», «c» o «r», una per colonna
    riga: int                         # riga del Markdown, per gli avvisi


def rendi_tabella(tab: Tabella, ctx: ContestoInLinea, in_scatola: bool) -> str:
    """Il LaTeX di una tabella: longtable nel testo, tabular in una scatola."""
    cella = ContestoInLinea(ctx.ancore, ctx.avvisi, in_tabella=True, riga=tab.riga)
    testa = " & ".join(r"\textbf{" + rendi(c, cella) + "}" if c else ""
                       for c in tab.intestazione) + r" \\"
    corpo: list[str] = []
    for i, riga in enumerate(tab.righe):
        celle = " & ".join(rendi(c, cella) for c in riga) + r" \\"
        corpo.append((r"\rigaTenue " if i % 2 == 1 else "") + celle)
    colonne = _colonne(tab)
    if in_scatola:
        # Dentro un riquadro: un po' d'aria sopra e sotto, come longtable
        # ne lascia nel testo, altrimenti i filetti toccano le righe vicine.
        return "\n".join([
            r"\par\medskip",
            r"{\small\noindent",
            r"\begin{tabular}{@{}" + colonne + "@{}}",
            r"\toprule", testa, r"\midrule", *corpo, r"\bottomrule",
            r"\end{tabular}\par}",
            r"\medskip",
        ])
    return "\n".join([
        r"\begingroup\small",
        r"\begin{longtable}{@{}" + colonne + "@{}}",
        r"\toprule", testa, r"\midrule\endfirsthead",
        r"\toprule", testa, r"\midrule\endhead",
        r"\bottomrule\endlastfoot",
        *corpo,
        r"\end{longtable}",
        r"\endgroup",
    ])


def _lunghezza(cella: list[Token]) -> int:
    """Quanto e' lunga una cella a vista: il codice monospazio pesa di più."""
    n = 0
    for f in cella:
        if f.type == "text":
            n += len(f.content)
        elif f.type == "code_inline":
            n += round(len(f.content) * 1.15) + 1
    return n


def _parola_più_lunga(cella: list[Token]) -> float:
    """La parte più lunga della cella che non può andare a capo, in caratteri.

    Il testo va a capo negli spazi; il codice lungo anche dopo . / _ , ( =
    (inline.py), il codice corto e' una scatola intera.
    """
    pezzi: list[float] = [0.0]
    for f in cella:
        if f.type == "text":
            pezzi += [len(p) for p in f.content.split()]
        elif f.type == "code_inline":
            if len(f.content) > SOGLIA_TABELLA:
                pezzi += [len(p) * 1.15 for p in re.split(r"(?<=[./_,(=])|\s+", f.content)]
            else:
                pezzi.append(len(f.content) * 1.15 + 1)
    return max(pezzi)


def _colonne(tab: Tabella) -> str:
    tutte = [tab.intestazione, *tab.righe]
    n = len(tab.allineamenti)
    massime = [max(_lunghezza(r[j]) for r in tutte) for j in range(n)]
    if sum(massime) + 3 * n <= _CARATTERI_IN_UNA_RIGA:
        return "".join(tab.allineamenti)
    pesi = [min(max(m, _PESO_MINIMO), _PESO_MASSIMO) for m in massime]
    # L'intestazione e' in grassetto: le sue lettere sono più larghe.
    minime = [(max(_parola_più_lunga(tab.intestazione[j]) * _GRASSETTO,
                   *(_parola_più_lunga(r[j]) for r in tab.righe))
               * _CARATTERE_MM + _MARGINI_MM) / _GIUSTEZZA_MM for j in range(n)]
    frazioni = _ripartisci(pesi, minime)
    tipo = {"l": "L", "c": "C", "r": "R"}
    return "".join(
        f"{tipo[a]}{{\\dimexpr {f:.3f}\\linewidth-2\\tabcolsep\\relax}}"
        for a, f in zip(tab.allineamenti, frazioni))


def _ripartisci(pesi: list[float], minime: list[float]) -> list[float]:
    """Frazioni della giustezza proporzionali ai pesi, mai sotto il minimo.

    Una colonna che proporzionalmente starebbe sotto il suo minimo lo
    prende; le altre si dividono ciò che resta, sempre in proporzione. Se i
    minimi da soli superano la giustezza, la tabella sborderà comunque: si
    tengono i minimi, riproporzionati.
    """
    if sum(minime) >= 1:
        return [m / sum(minime) for m in minime]
    fisse: dict[int, float] = {}
    while True:
        libere = [j for j in range(len(pesi)) if j not in fisse]
        resto = 1 - sum(fisse.values())
        peso_libero = sum(pesi[j] for j in libere)
        frazioni = {j: resto * pesi[j] / peso_libero for j in libere}
        sotto = [j for j in libere if frazioni[j] < minime[j]]
        if not sotto:
            frazioni.update(fisse)
            return [frazioni[j] for j in range(len(pesi))]
        for j in sotto:
            fisse[j] = minime[j]
