"""Il contenuto in linea di un blocco: testo, grassetto, corsivo, codice, link.

markdown-it consegna il contenuto di un paragrafo come una sequenza piatta di
pezzi (testo, apertura del grassetto, codice, chiusura…): qui ciascuno
diventa il suo LaTeX, nello stesso ordine.

Due scelte da sapere:

- IL CODICE IN LINEA corto e' la scatola grigia \\cod delle guide; quello
  lungo, o con spazi dentro, e' \\mdCodiceLungo, monospazio senza scatola che
  va a capo dopo i punti e le barre. Una scatola non si spezza: una riga di
  codice di sessanta caratteri in \\cod esce dal margine.

- LE VIRGOLETTE dritte del Markdown diventano quelle tipografiche, aperte e
  chiuse a turno dentro lo stesso paragrafo; l'apice dopo una lettera e'
  un apostrofo. Nel codice restano dritte (testo.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from markdown_it.token import Token

from .ancore import Ancore
from .testo import codice_in_linea, testo

# Oltre questa lunghezza il codice in linea va a capo invece di stare in una
# scatola. Nelle celle di tabella le colonne sono strette: la soglia e' più
# bassa. Con degli spazi dentro conta di più: «x = 1» sta in una scatola,
# un'istruzione intera no. 26 e non 28: con IBM Plex Mono una scatola di 28
# caratteri a fine riga esce dal margine.
SOGLIA_TESTO = 26
SOGLIA_TABELLA = 16
SOGLIA_CON_SPAZI = 18


@dataclass
class ContestoInLinea:
    """Ciò che serve a scrivere il contenuto in linea di un blocco."""

    ancore: Ancore
    avvisi: list[str]
    in_tabella: bool = False
    riga: int = 0                     # riga del Markdown, per gli avvisi


@dataclass
class _Virgolette:
    """Lo stato delle virgolette dritte dentro un paragrafo."""

    doppie_aperte: bool = False
    ultimo: str = " "                 # l'ultimo carattere scritto


def testo_semplice(figli: list[Token]) -> str:
    """Il testo visibile, senza formattazione: per ancore e riconoscimenti."""
    return "".join(f.content for f in figli if f.type in ("text", "code_inline"))


def codice(s: str, in_tabella: bool) -> str:
    """Codice in linea: scatola se corto, monospazio a capo se lungo."""
    soglia = SOGLIA_TABELLA if in_tabella else SOGLIA_TESTO
    if " " in s.strip():
        soglia = min(soglia, SOGLIA_CON_SPAZI)
    if len(s) > soglia:
        return r"\mdCodiceLungo{" + codice_in_linea(s, spezzabile=True) + "}"
    return r"\cod{" + codice_in_linea(s, spezzabile=False) + "}"


def rendi(figli: list[Token], ctx: ContestoInLinea) -> str:
    """Il LaTeX della sequenza in linea di un blocco."""
    pezzi: list[str] = []
    chiusure: list[str] = []          # per i link annidati nel grassetto e simili
    virgolette = _Virgolette()
    for f in figli:
        if f.type == "text":
            pezzi.append(_testo_con_virgolette(f.content, virgolette))
        elif f.type == "code_inline":
            pezzi.append(codice(f.content, ctx.in_tabella))
            virgolette.ultimo = "x"   # «`foo`'s»: l'apice dopo il codice e' un apostrofo
        elif f.type == "softbreak":
            pezzi.append("\n")
            virgolette.ultimo = " "
        elif f.type == "hardbreak":
            pezzi.append("\\\\\n")
            virgolette.ultimo = " "
        elif f.type in ("strong_open", "em_open", "s_open"):
            pezzi.append({"strong_open": r"\textbf{", "em_open": r"\emph{",
                          "s_open": "{"}[f.type])
        elif f.type in ("strong_close", "em_close", "s_close"):
            pezzi.append("}")
        elif f.type == "link_open":
            apertura, chiusura = _link(f.attrs.get("href", ""), ctx)
            pezzi.append(apertura)
            chiusure.append(chiusura)
        elif f.type == "link_close":
            pezzi.append(chiusure.pop())
        elif f.type == "html_inline":
            pezzi.append(testo(f.content))
        elif f.type == "image":
            pezzi.append("[" + testo(f.content or "") + "]")
        else:
            raise ValueError(f"riga {ctx.riga}: elemento in linea non previsto: {f.type}")
    return "".join(pezzi)


def _link(href: str, ctx: ContestoInLinea) -> tuple[str, str]:
    """Apertura e chiusura di un collegamento."""
    if href.startswith("#"):
        etichetta = ctx.ancore.etichetta(href[1:])
        if etichetta:
            return r"\hyperref[" + etichetta + "]{", "}"
        ctx.avvisi.append(f"riga {ctx.riga}: il collegamento {href} non punta a "
                          f"nessun titolo: nel PDF resta testo semplice")
        return "{", "}"
    if href.startswith(("http://", "https://", "mailto:")):
        url = href.replace("\\", "/").replace("#", r"\#").replace("%", r"\%")
        return r"\href{" + url + "}{", "}"
    # Un altro file del progetto (GUIDE_REGIME.md…): nel PDF non si apre.
    return "{", "}"


def _testo_con_virgolette(s: str, stato: _Virgolette) -> str:
    pezzi: list[str] = []
    for i, c in enumerate(s):
        dopo = s[i + 1] if i + 1 < len(s) else " "
        if c == '"':
            pezzi.append("''" if stato.doppie_aperte else "``")
            stato.doppie_aperte = not stato.doppie_aperte
        elif c == "'":
            apre = not stato.ultimo.isalnum() and stato.ultimo not in ".,;:!?)]}" \
                and (dopo.isalnum() or dopo in "`\"")
            pezzi.append("`" if apre else "'")
        else:
            pezzi.append(testo(c))
        stato.ultimo = c
    return "".join(pezzi)
