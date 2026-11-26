#!/usr/bin/env python3
"""Prova del convertitore da Markdown a LaTeX (strumenti/md_latex/).

Casi piccoli, uno per regola: se una modifica al convertitore ne rompe una,
qui si vede quale, prima di rigenerare le guide e cercare la differenza in
ottanta pagine di PDF.

    python3 strumenti/prova-md-latex.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from md_latex.documento import converti, livelli          # noqa: E402
from md_latex.guide import Fonte                           # noqa: E402
from md_latex.testo import CarattereSconosciuto, corpo_listato, testo  # noqa: E402

FONTE = Fonte("prova.md", "prova", "p")
esiti: list[bool] = []


def verifica(condizione: bool, cosa: str, dettaglio: str = "") -> None:
    esiti.append(condizione)
    print(f"  {'OK  ' if condizione else 'FAIL'} {cosa}" + (f"  [{dettaglio}]" if not condizione and dettaglio else ""))


def tex(md: str) -> str:
    return converti(md, FONTE).tex


# --- testo
verifica(testo("a_b & 50% #1 {x}") == r"a\_b \& 50\% \#1 \{x\}", "speciali di LaTeX nel testo")
verifica(testo("è «così» — sì") == r"\`{e} \guillemotleft{}cos\`{\i}\guillemotright{} --- s\`{\i}",
         "accenti, virgolette basse e lineetta", testo("è «così» — sì"))
try:
    testo("☃")
    verifica(False, "un carattere sconosciuto ferma la generazione")
except CarattereSconosciuto as e:
    verifica("U+2603" in str(e), "un carattere sconosciuto ferma la generazione, con il suo codice")
verifica(corpo_listato("x = '«a»'  # ✅") == "x = '(*@\\guillemotleft{}@*)a(*@\\guillemotright{}@*)'  # (*@\\mdSi{}@*)",
         "nel listato il non ASCII esce in fuga, il resto resta com'e'")
verifica(corpo_listato("├── a\n└── b").count("(*@") == 6, "gli alberi delle cartelle sono disegnati")

# --- titoli e livelli
verifica(livelli([1, 2, 4, 4, 3, 4, 2]) == [1, 2, 3, 3, 3, 4, 2], "un #### sotto un ## e' una sezione")
t = tex("# Titolo\n\nIntro.\n\n## Contents\n\n- [Uno](#uno)\n\n## Uno\n\n### 1. Passo\n\n#### Dettaglio\n")
verifica(r"\chapter*{Titolo}" in t and "Intro." in t, "il # apre il capitolo senza numero, con il testo che lo segue")
verifica("Contents" not in t, "l'indice del Markdown non si riporta")
verifica(r"\chapter{Uno}\label{p:uno}" in t, "## e' un capitolo, con l'etichetta dell'ancora di GitHub")
verifica(r"\section*{1. Passo}" in t and r"\numberline{}1. Passo" in t,
         "un titolo con il suo numero non ne prende un altro ed entra nell'indice")
verifica(r"\subsection{Dettaglio}" in t, "#### sotto ### e' una sottosezione")

# --- in linea
t = tex('# T\n\nVedi [la sezione](#due) e "questo", l\'apice e `x = 1`.\n\n## Due\n')
verifica(r"\hyperref[p:due]{la sezione}" in t, "un collegamento interno porta al titolo")
verifica("``questo''" in t and "l'apice" in t, "virgolette tipografiche, apostrofo dritto")
verifica(r"\cod{x\ =\ 1}" in t, "codice corto nella scatola, spazi tenuti")
lungo = "core.custom_indicators.read_indicator(name)"
t = tex(f"# T\n\nUsa `{lungo}` qui.\n")
verifica(r"\mdCodiceLungo{core.\allowbreak{}" in t, "codice lungo che va a capo dopo i punti")
conv = converti("# T\n\nVedi [x](#non-esiste).\n", FONTE)
verifica(any("non-esiste" in a for a in conv.avvisi), "un'ancora che non esiste e' un avviso")

# --- blocchi
t = tex("# T\n\n> **WARNING** attento\n\n> una nota\n\n```python\nprint('a')\n```\n\n```\nlibero\n```\n")
verifica(r"\begin{mdAttenzione}" in t and r"\begin{mdNota}" in t, "le citazioni sono riquadri, WARNING in quello d'attenzione")
verifica(r"\begin{mdCodice}{python}{Python}" in t, "il blocco Python ha il suo titolo")
verifica(r"\begin{mdCodiceSemplice}{testo}" in t, "il blocco senza linguaggio non ha barra del titolo")
t = tex("# T\n\n3. tre\n4. quattro\n   - sotto\n")
verifica(r"\begin{enumerate}[start=3]" in t and r"\begin{itemize}" in t, "elenco numerato che parte da 3, con un elenco dentro")
t = tex("# T\n\n| a | b |\n|---|--:|\n| `x` | 2 |\n\n- voce\n\n  | c | d |\n  |---|---|\n  | 1 | 2 |\n")
verifica(r"\begin{longtable}{@{}lr@{}}" in t, "tabella nel testo: longtable, colonne naturali allineate")
verifica(r"\begin{tabular}" in t, "tabella in un elenco: tabular")

falliti = esiti.count(False)
print(f"\n{len(esiti) - falliti} controlli superati, {falliti} falliti")
sys.exit(1 if falliti else 0)
