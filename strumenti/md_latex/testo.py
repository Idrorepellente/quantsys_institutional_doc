"""I caratteri di un Markdown in LaTeX, nei tre contesti in cui compaiono.

Lo stesso carattere si scrive in tre modi diversi:

    testo normale     «_» diventa \\_, «"» si lascia alle virgolette (inline.py)
    codice in linea   come il testo, ma lo spazio si tiene e gli apici restano
                      dritti: chi copia `x = 'a'` deve copiare un apice vero
    corpo di listato  non si tocca nulla: listings legge il testo cosi' com'e'.
                      Solo i caratteri non ASCII escono dal listato con una
                      sequenza (*@ ... @*), perche' listings non sopporta
                      UTF-8 (strumenti/controlla-ascii.py spiega perche').

I caratteri non ASCII sono tutti elencati qui. Uno che non c'e' ferma la
generazione con il suo codice Unicode: e' meglio che vederlo uscire nel PDF
come un quadratino, o fermare pdfLaTeX con un errore che indica il file
.listing intermedio e non il punto del Markdown.
"""
from __future__ import annotations

import unicodedata


class CarattereSconosciuto(ValueError):
    """Un carattere non ASCII che queste tabelle non sanno scrivere."""

    def __init__(self, carattere: str) -> None:
        nome = unicodedata.name(carattere, "senza nome")
        super().__init__(f"carattere non previsto: {carattere!r} "
                         f"(U+{ord(carattere):04X}, {nome})")
        self.carattere = carattere


# Delimitatori della fuga dal listato: l'ambiente mdCodice (comune/stile-md.tex)
# li dichiara con escapeinside. Non compaiono mai nel codice Python di Lyra.
FUGA_APRI, FUGA_CHIUDI = "(*@", "@*)"

_SPECIALI: dict[str, str] = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#",
    "$": r"\$", "%": r"\%", "&": r"\&", "_": r"\_",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "|": r"\textbar{}", "<": r"\textless{}", ">": r"\textgreater{}",
}

# Nel codice in linea gli apici e le virgolette restano dritti.
_SPECIALI_CODICE: dict[str, str] = {
    **_SPECIALI,
    "'": r"\textquotesingle{}", "`": r"\textasciigrave{}",
    '"': r"\textquotedbl{}",
}

# Dopo questi caratteri il codice in linea lungo puo' andare a capo: sono i
# punti in cui un nome di file o un'espressione si leggono comunque bene
# spezzati («core.» in fondo alla riga, «chart» all'inizio della seguente).
_DOPO_SI_SPEZZA = frozenset("./_,(=")

_SIMBOLI: dict[str, str] = {
    "§": r"\S{}", "«": r"\guillemotleft{}", "»": r"\guillemotright{}",
    "‹": r"\guilsinglleft{}", "›": r"\guilsinglright{}",
    "²": r"\textsuperscript{2}", "³": r"\textsuperscript{3}",
    "·": r"\textperiodcentered{}", "×": r"\texttimes{}",
    "—": "---", "–": "--", "…": r"\dots{}",
    "→": r"\textrightarrow{}", "←": r"\textleftarrow{}",
    "↑": r"\textuparrow{}", "↓": r"\textdownarrow{}",
    "∈": r"\ensuremath{\in}", "∉": r"\ensuremath{\notin}",
    "−": r"\textminus{}", "±": r"\textpm{}",
    "≥": r"\ensuremath{\geq}", "≤": r"\ensuremath{\leq}",
    "≈": r"\ensuremath{\approx}", "≠": r"\ensuremath{\neq}",
    "°": r"\textdegree{}", "€": r"\texteuro{}",
    "’": "'", "‘": "`", "“": "``", "”": "''",
    "⚠": r"\mdAvviso{}", "✅": r"\mdSi{}", "✓": r"\mdSi{}", "✔": r"\mdSi{}",
    "❌": r"\mdNo{}", "✗": r"\mdNo{}", "✘": r"\mdNo{}",
    " ": "~",          # spazio non separabile
    "️": "",           # selettore di variante delle emoji: non si vede
}

# Nel listato le lineette non diventano legature (il monospazio le ha
# spente: comune/preambolo.tex), quindi servono i comandi; le linee degli
# alberi di cartelle sono disegnate larghe un carattere (comune/stile-md.tex).
_SIMBOLI_LISTATO: dict[str, str] = {
    **_SIMBOLI,
    "—": r"\textemdash{}", "–": r"\textendash{}",
    "’": r"\textquoteright{}", "‘": r"\textquoteleft{}",
    "“": r"\textquotedblleft{}", "”": r"\textquotedblright{}",
    "→": r"\ensuremath{\rightarrow}", "←": r"\ensuremath{\leftarrow}",
    "─": r"\mdAlberoO{}", "│": r"\mdAlberoV{}",
    "├": r"\mdAlberoT{}", "└": r"\mdAlberoL{}",
    " ": " ",
}

_ACCENTI: dict[str, str] = {
    "̀": "\\`", "́": "\\'", "̂": "\\^", "̃": "\\~",
    "̈": '\\"', "̧": "\\c",
}


def _lettera_accentata(carattere: str) -> str:
    """é, è, à… come lettera base più accento; la i perde il puntino."""
    scomposto = unicodedata.normalize("NFD", carattere)
    if len(scomposto) == 2 and scomposto[0].isascii() and scomposto[1] in _ACCENTI:
        base = r"\i" if scomposto[0] == "i" else scomposto[0]
        return f"{_ACCENTI[scomposto[1]]}{{{base}}}"
    raise CarattereSconosciuto(carattere)


def _non_ascii(carattere: str, simboli: dict[str, str]) -> str:
    if carattere in simboli:
        return simboli[carattere]
    return _lettera_accentata(carattere)


def testo(s: str) -> str:
    """Testo normale: i caratteri speciali di LaTeX e quelli non ASCII."""
    pezzi: list[str] = []
    for c in s:
        if c in _SPECIALI:
            pezzi.append(_SPECIALI[c])
        elif c.isascii():
            pezzi.append(c)
        else:
            pezzi.append(_non_ascii(c, _SIMBOLI))
    return "".join(pezzi)


def codice_in_linea(s: str, spezzabile: bool) -> str:
    """Il contenuto di `codice`: per \\cod (una scatola) o per \\mdCodiceLungo.

    Nella scatola gli spazi restano tutti (\\ ); nel codice lungo sono spazi
    normali, dove la riga puo' andare a capo, e dopo . / _ , ( = si aggiunge
    un punto di a capo senza trattino.
    """
    pezzi: list[str] = []
    for c in s:
        if c == " ":
            pezzi.append(" " if spezzabile else r"\ ")
        elif c in _SPECIALI_CODICE:
            pezzi.append(_SPECIALI_CODICE[c])
        elif c.isascii():
            pezzi.append(c)
        else:
            pezzi.append(_non_ascii(c, _SIMBOLI))
        if spezzabile and c in _DOPO_SI_SPEZZA:
            pezzi.append(r"\allowbreak{}")
    return "".join(pezzi)


def corpo_listato(s: str) -> str:
    """Il corpo di un blocco di codice: ASCII com'e', il resto in fuga."""
    if FUGA_APRI in s or FUGA_CHIUDI in s:
        raise ValueError(f"il codice contiene {FUGA_APRI} o {FUGA_CHIUDI}, "
                         f"che il listato usa per i caratteri non ASCII")
    pezzi: list[str] = []
    for c in s:
        if c.isascii():
            pezzi.append(c)
        else:
            pezzi.append(FUGA_APRI + _non_ascii(c, _SIMBOLI_LISTATO) + FUGA_CHIUDI)
    return "".join(pezzi)


def ascii_semplice(s: str) -> str:
    """Una stringa leggibile senza accenti né simboli: per etichette e slug."""
    scomposto = unicodedata.normalize("NFKD", s)
    return "".join(c for c in scomposto if c.isascii())
