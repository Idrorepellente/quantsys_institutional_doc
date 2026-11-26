"""Una guida intera: dal Markdown al .tex dei suoi capitoli, e il file principale.

LA FORMA. Il titolo # del Markdown apre un capitolo senza numero con il testo
che lo segue (che cos'e' l'artefatto); ogni ## e' un capitolo, ogni ### una
sezione, ogni #### una sottosezione. Se il PDF ha più guide, ciascuna e' una
parte. L'indice ## Contents del Markdown, fatto di collegamenti, non si
riporta: il PDF ha il suo.

Il .tex generato si rigenera con `make guide-md APP=…` e non si modifica a
mano: la modifica andrebbe persa alla prossima generazione, e il PDF
smetterebbe di dire quello che dice il Markdown.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from markdown_it import MarkdownIt
from markdown_it.token import Token

from .ancore import Ancore
from .blocchi import Scrittore
from .guide import Fonte, GuidaPdf
from .inline import ContestoInLinea, rendi, testo_semplice
from .testo import testo

# I titoli ## che sono solo l'indice del Markdown.
_TITOLI_INDICE = {"contents", "table of contents", "index", "indice"}

_COMANDI = {1: "chapter", 2: "chapter", 3: "section", 4: "subsection",
            5: "subsubsection", 6: "paragraph"}


@dataclass
class Conversione:
    """Il .tex di una guida e ciò che conviene sapere su come e' andata."""

    tex: str
    avvisi: list[str] = field(default_factory=list)


def lettore() -> MarkdownIt:
    """CommonMark con le tabelle di GitHub, come le mostra GitHub."""
    return MarkdownIt("commonmark").enable("table").enable("strikethrough")


def converti(md: str, fonte: Fonte) -> Conversione:
    """Il .tex dei capitoli di una guida."""
    token = lettore().parse(md)
    avvisi: list[str] = []
    ancore = Ancore(fonte.prefisso)
    # Le ancore si registrano tutte prima di scrivere: un collegamento può
    # puntare a un titolo che viene dopo, e i doppioni si contano come GitHub.
    titoli = [i for i, t in enumerate(token) if t.type == "heading_open"]
    etichette = {i: ancore.registra(testo_semplice(token[i + 1].children or []))
                 for i in titoli}
    if not titoli or token[titoli[0]].tag != "h1":
        raise ValueError(f"{fonte.percorso}: manca il titolo # in cima")
    primo = titoli[0]
    tolti = _indice_del_markdown(token, titoli)
    corpo = [t for i, t in enumerate(token[primo + 3:], start=primo + 3) if i not in tolti]
    profondita = livelli([int(token[i].tag[1]) for i in titoli])
    titoli_corpo = [(etichette[i], profondita[n]) for n, i in enumerate(titoli)
                    if n > 0 and i not in tolti]

    scrittore = Scrittore(corpo, ancore, avvisi, lambda livello: _COMANDI[livello])
    scrittore.usa_titoli(titoli_corpo)
    titolo = rendi(token[primo + 1].children or [],
                   ContestoInLinea(ancore, avvisi, riga=1))
    pezzi = [_intestazione(fonte, md)]
    if fonte.parte:
        pezzi.append(f"\\part{{{testo(fonte.parte)}}}")
    pezzi.append("\n".join([
        f"\\chapter*{{{titolo}}}\\phantomsection",
        f"\\addcontentsline{{toc}}{{chapter}}{{{titolo}}}",
        f"\\markboth{{{titolo}}}{{}}\\label{{{etichette[primo]}}}",
    ]))
    pezzi.append(scrittore.blocchi())
    return Conversione("\n\n".join(p for p in pezzi if p) + "\n", avvisi)


def livelli(cancelletti: list[int]) -> list[int]:
    """Il livello di ogni titolo nella gerarchia, dal numero dei suoi #.

    Un Markdown può saltare un livello (un #### subito sotto un ##): GitHub
    lo mostra solo più piccolo, LaTeX ne farebbe la sottosezione «3.0.1». Qui
    un titolo e' figlio dell'ultimo titolo con meno # e fratello di quelli
    con lo stesso numero: il #### sotto un ## diventa una sezione, e i ####
    che lo seguono restano suoi fratelli, non suoi figli.
    """
    risultato: list[int] = []
    pila: list[int] = []                  # i # degli antenati aperti
    for n in cancelletti:
        while pila and pila[-1] >= n:
            pila.pop()
        risultato.append(len(pila) + 1)
        pila.append(n)
    return risultato


def _indice_del_markdown(token: list[Token], titoli: list[int]) -> set[int]:
    """Gli indici dei token della sezione ## Contents, se c'e'."""
    for n, i in enumerate(titoli):
        semplice = testo_semplice(token[i + 1].children or []).strip().lower()
        if token[i].tag == "h2" and semplice in _TITOLI_INDICE:
            fine = next((j for j in titoli[n + 1:] if token[j].tag in ("h1", "h2")),
                        len(token))
            return set(range(i, fine))
    return set()


def _intestazione(fonte: Fonte, md: str) -> str:
    impronta = hashlib.sha256(md.encode("utf-8")).hexdigest()[:12]
    return "\n".join([
        "% " + "=" * 75,
        f"%  artefatti/{fonte.nome}.tex --- GENERATO: non modificarlo a mano",
        "% " + "=" * 75,
        f"%  Fonte: {fonte.percorso} dell'app (sha256 {impronta}).",
        "%  Si rigenera con   make guide-md APP=/percorso/dell/app",
        "%  e si controlla con make citazioni APP=/percorso/dell/app",
        "% " + "=" * 75,
    ])


def file_principale(guida: GuidaPdf) -> str:
    """Il .tex principale di un PDF: preambolo, copertina, indice, capitoli."""
    riga1, riga2 = (testo(r) for r in guida.titolo)
    sottotitolo = r"\\".join(testo(r) for r in guida.sottotitolo.split("\n"))
    nomi_file = [r"\file{" + testo(f.percorso) + "}" for f in guida.fonti]
    elenco = " and ".join(nomi_file)
    plurale = len(guida.fonti) > 1
    riquadro = "\n".join([
        rf"\textbf{{What this is.}} The PDF edition of {elenco}: the "
        rf"{'guides' if plurale else 'guide'} the agent reads before it writes "
        rf"{testo(guida.artefatto)}. The text is {'theirs' if plurale else 'the same'}: "
        rf"this document is generated from {'them' if plurale else 'it'}.\par",
        r"\vspace{4pt}",
        r"\textbf{If the two ever differ}, the Markdown file that ships with "
        r"Lyra is the reference: it is the one the agent reads. The original of "
        r"each file is on the documentation page of the site.\par",
    ])
    capitoli = "\n".join(rf"\input{{artefatti/{f.nome}}}" for f in guida.fonti)
    nome = testo(guida.nome_breve)
    return "\n".join([
        "% " + "=" * 75,
        f"%  {guida.nome}.tex --- GENERATO da strumenti/genera-guide.py",
        "% " + "=" * 75,
        "%  Il PDF di " + ", ".join(f.percorso for f in guida.fonti) + ".",
        "%  Il testo e' quello del Markdown dell'app: si rigenera con",
        "%      make guide-md APP=/percorso/dell/app",
        "%  Si compila con   make guide   (o: latexmk -pdf " + guida.nome + ")",
        "% " + "=" * 75,
        r"\documentclass[11pt, a4paper, twoside, openany]{book}",
        "",
        r"\newcommand{\lyraLingua}{english}",
        r"\input{comune/preambolo}",
        r"\input{comune/stile-md}",
        "",
        r"\hypersetup{",
        rf"  pdftitle  = {{Lyra \textemdash\ {nome}}},",
        r"  pdfauthor = {Lyra Capital},",
        rf"  pdfsubject = {{How to write {testo(guida.artefatto)} for Lyra}},",
        rf"  pdfkeywords = {{{testo(guida.argomenti)}}},",
        r"  pdflang = {en-GB},",
        r"}",
        rf"\mdTestate{{{nome}}}",
        "",
        r"\begin{document}",
        "",
        r"\frontmatter",
        rf"\mdCopertina{{{riga1}}}{{{riga2}}}{{{sottotitolo}}}{{%",
        riquadro + "}",
        "",
        r"\tableofcontents",
        "",
        r"\mainmatter",
        "",
        capitoli,
        "",
        r"\end{document}",
        "",
    ])
