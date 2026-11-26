"""I blocchi del Markdown: titoli, paragrafi, elenchi, codice, citazioni, tabelle.

markdown-it consegna il documento come una sequenza piatta di token, con
aperture e chiusure (`bullet_list_open` … `bullet_list_close`). La classe
Scrittore la percorre una volta, dall'inizio alla fine, e scrive ogni blocco
con l'ambiente delle guide:

    # titolo            il comando che documento.py associa al livello
    paragrafo           testo, separato da una riga vuota
    - elenco / 1.       itemize / enumerate (con il numero di partenza)
    ```python           l'ambiente mdCodice, con il nome del linguaggio
    > citazione         il riquadro mdNota, o mdAttenzione se comincia con
                        WARNING, IMPORTANT o il segnale ⚠
    | tabella |         tabelle.py
    ---                 un filetto corto, se non annuncia un titolo

Un titolo con il proprio numero nel testo («1. Create the folder») non
prende anche quello di LaTeX: resta come nel Markdown, senza numero
automatico, ed entra comunque nell'indice.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional

from markdown_it.token import Token

from .ancore import Ancore
from .inline import ContestoInLinea, rendi, testo_semplice
from .tabelle import Tabella, rendi_tabella
from .testo import corpo_listato, testo

# Il linguaggio del blocco: per listings (le alias sono in comune/) e per il
# titolo del riquadro. Un linguaggio sconosciuto si compone come testo.
_LINGUAGGI: dict[str, tuple[str, str]] = {
    "python": ("python", "Python"), "py": ("python", "Python"),
    "yaml": ("yaml", "YAML"), "yml": ("yaml", "YAML"),
    "json": ("json", "JSON"),
    "bash": ("console", "Shell"), "sh": ("console", "Shell"),
    "shell": ("console", "Shell"), "console": ("console", "Shell"),
    "powershell": ("console", "PowerShell"),
    "sql": ("sql", "SQL"), "html": ("html", "HTML"), "css": ("css", "CSS"),
    "js": ("js", "JavaScript"), "javascript": ("js", "JavaScript"),
    "ts": ("ts", "TypeScript"), "typescript": ("ts", "TypeScript"),
    "text": ("testo", ""), "txt": ("testo", ""), "plain": ("testo", ""),
}

# Le citazioni che cominciano così sono avvertimenti, non note.
_AVVERTIMENTO = re.compile(r"^\W*(warning|important|caution|danger|attention)\b", re.I)

_NUMERO_NEL_TITOLO = re.compile(r"^\d+(\.\d+)*\.?\s")

# I comandi di sezione e il loro livello nell'indice.
_LIVELLO_INDICE = {"part": "part", "chapter": "chapter", "section": "section",
                   "subsection": "subsection", "subsubsection": "subsubsection"}


@dataclass
class Titolo:
    """Un titolo del Markdown, già scritto in LaTeX."""

    livello: int
    testo_semplice: str
    latex: str
    etichetta: str


class Scrittore:
    """Percorre i token di una guida e scrive i blocchi in LaTeX."""

    def __init__(self, token: list[Token], ancore: Ancore, avvisi: list[str],
                 comando_titolo: Callable[[int], str]) -> None:
        self._t = token
        self._i = 0
        self._ancore = ancore
        self._avvisi = avvisi
        self._comando = comando_titolo
        self._titoli = iter(())          # (etichetta, livello), in ordine

    # --------------------------------------------------------------- uso
    def usa_titoli(self, titoli: list[tuple[str, int]]) -> None:
        """Etichetta e livello di ogni titolo, nell'ordine del testo.

        Le etichette sono registrate prima (un link può puntare in avanti);
        il livello e' quello nella gerarchia, non il numero di # (vedi
        documento.livelli).
        """
        self._titoli = iter(titoli)

    def blocchi(self, fine: Optional[str] = None, in_scatola: bool = False) -> str:
        """Scrive i blocchi fino al token `fine` (escluso) o alla fine."""
        pezzi: list[str] = []
        while self._i < len(self._t) and self._t[self._i].type != fine:
            pezzo = self._blocco(in_scatola)
            if pezzo:
                pezzi.append(pezzo)
        return "\n\n".join(pezzi)

    # ------------------------------------------------------------ blocchi
    def _blocco(self, in_scatola: bool) -> str:
        t = self._t[self._i]
        if t.type == "heading_open":
            return self._titolo()
        if t.type == "paragraph_open":
            testo_par = self._in_linea(self._t[self._i + 1])
            self._i += 3                                  # open, inline, close
            return testo_par
        if t.type in ("bullet_list_open", "ordered_list_open"):
            return self._elenco()
        if t.type in ("fence", "code_block"):
            self._i += 1
            return self._codice(t)
        if t.type == "blockquote_open":
            return self._citazione()
        if t.type == "table_open":
            return self._tabella(in_scatola)
        if t.type == "hr":
            self._i += 1
            prossimo = self._t[self._i].type if self._i < len(self._t) else None
            return "" if prossimo in (None, "heading_open") else r"\mdSeparatore"
        if t.type == "html_block":
            self._i += 1
            return testo(t.content.strip())
        raise ValueError(f"riga {self._riga(t)}: blocco non previsto: {t.type}")

    def _titolo(self) -> str:
        apri, inline = self._t[self._i], self._t[self._i + 1]
        self._i += 3
        semplice = testo_semplice(inline.children or [])
        latex = self._in_linea(inline)
        etichetta, livello = next(self._titoli)
        comando = self._comando(livello)
        if _NUMERO_NEL_TITOLO.match(semplice):
            # Il numero c'è già nel testo: niente numero di LaTeX, ma nell'indice.
            voce = _LIVELLO_INDICE.get(comando, comando)
            return (f"\\{comando}*{{{latex}}}\\phantomsection\n"
                    f"\\addcontentsline{{toc}}{{{voce}}}{{\\protect\\numberline{{}}{latex}}}"
                    f"\\label{{{etichetta}}}")
        return f"\\{comando}{{{latex}}}\\label{{{etichetta}}}"

    def _elenco(self) -> str:
        apri = self._t[self._i]
        self._i += 1
        ordinato = apri.type == "ordered_list_open"
        ambiente = "enumerate" if ordinato else "itemize"
        inizio = int(apri.attrs.get("start", 1)) if ordinato else 1
        opzioni = f"[start={inizio}]" if inizio != 1 else ""
        voci: list[str] = []
        chiusura = "ordered_list_close" if ordinato else "bullet_list_close"
        while self._t[self._i].type != chiusura:
            assert self._t[self._i].type == "list_item_open"
            self._i += 1
            voci.append(r"\item " + self.blocchi("list_item_close", in_scatola=True))
            self._i += 1                                   # list_item_close
        self._i += 1                                       # chiusura dell'elenco
        return "\n".join([f"\\begin{{{ambiente}}}{opzioni}", *voci, f"\\end{{{ambiente}}}"])

    def _codice(self, t: Token) -> str:
        nome = (t.info or "").strip().split()[0].lower() if (t.info or "").strip() else ""
        lingua, titolo = _LINGUAGGI.get(nome, ("testo", nome.upper() if nome else ""))
        corpo = t.content[:-1] if t.content.endswith("\n") else t.content
        try:
            corpo = corpo_listato(corpo)
        except ValueError as e:
            raise ValueError(f"riga {self._riga(t)}: {e}") from None
        ambiente = "mdCodice" if titolo else "mdCodiceSemplice"
        if f"\\end{{{ambiente}}}" in corpo:
            raise ValueError(f"riga {self._riga(t)}: il codice contiene \\end{{{ambiente}}}")
        argomenti = f"{{{lingua}}}{{{titolo}}}" if titolo else f"{{{lingua}}}"
        return f"\\begin{{{ambiente}}}{argomenti}\n{corpo}\n\\end{{{ambiente}}}"

    def _citazione(self) -> str:
        apertura = self._t[self._i]
        self._i += 1
        primo = next((x for x in self._t[self._i:] if x.type == "inline"), None)
        avverte = bool(primo and _AVVERTIMENTO.match(testo_semplice(primo.children or [])))
        dentro = self.blocchi("blockquote_close", in_scatola=True)
        self._i += 1
        ambiente = "mdAttenzione" if avverte else "mdNota"
        if not dentro:
            self._avvisi.append(f"riga {self._riga(apertura)}: citazione vuota")
            return ""
        return f"\\begin{{{ambiente}}}\n{dentro}\n\\end{{{ambiente}}}"

    def _tabella(self, in_scatola: bool) -> str:
        apri = self._t[self._i]
        intestazione: list[list[Token]] = []
        righe: list[list[list[Token]]] = []
        allineamenti: list[str] = []
        in_testa = False
        riga: list[list[Token]] = []
        while self._t[self._i].type != "table_close":
            t = self._t[self._i]
            if t.type == "thead_open":
                in_testa = True
            elif t.type == "tbody_open":
                in_testa = False
            elif t.type == "tr_open":
                riga = []
            elif t.type in ("th_open", "td_open") and in_testa:
                stile = t.attrs.get("style", "") or ""
                allineamenti.append("r" if "right" in stile else "c" if "center" in stile else "l")
            elif t.type == "inline":
                riga.append(t.children or [])
            elif t.type == "tr_close":
                (intestazione.extend if in_testa else righe.append)(riga)
            self._i += 1
        self._i += 1
        tab = Tabella(intestazione, righe, allineamenti, self._riga(apri))
        return rendi_tabella(tab, self._contesto(apri), in_scatola)

    # ----------------------------------------------------------- servizio
    def _in_linea(self, inline: Token) -> str:
        return rendi(inline.children or [], self._contesto(inline))

    def _contesto(self, t: Token) -> ContestoInLinea:
        return ContestoInLinea(self._ancore, self._avvisi, riga=self._riga(t))

    @staticmethod
    def _riga(t: Token) -> int:
        return (t.map[0] + 1) if t.map else 0
