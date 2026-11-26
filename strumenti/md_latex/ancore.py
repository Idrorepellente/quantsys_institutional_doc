"""I titoli di una guida e i collegamenti interni che li puntano.

Nel Markdown un collegamento interno e' `[Exit Policy](#exit-policy-tpsl)`:
l'ancora e' il titolo come lo trasforma GitHub (minuscole, punteggiatura
tolta, spazi in trattini, un -1, -2… ai doppioni). Qui si rifa' la stessa
trasformazione, cosi' ogni ancora del Markdown diventa un'etichetta LaTeX e
il collegamento funziona anche nel PDF.

Le etichette hanno un prefisso per guida (`custom:`, `blueprint:`…): due
guide nello stesso PDF possono avere un titolo uguale senza scontrarsi.
"""
from __future__ import annotations

import re
from typing import Optional

from .testo import ascii_semplice

# GitHub toglie tutto cio' che non e' lettera, cifra, trattino, trattino
# basso o spazio; \w di Python comprende le lettere accentate, come GitHub.
_PUNTEGGIATURA = re.compile(r"[^\w\- ]", re.UNICODE)


def ancora_github(titolo: str) -> str:
    """L'ancora che GitHub dà a un titolo, senza il numero dei doppioni."""
    return _PUNTEGGIATURA.sub("", titolo.strip().lower()).replace(" ", "-")


class Ancore:
    """Le ancore dei titoli di una guida, registrate nell'ordine del testo."""

    def __init__(self, prefisso: str) -> None:
        self._prefisso = prefisso
        self._contati: dict[str, int] = {}
        self._etichette: dict[str, str] = {}      # ancora -> etichetta LaTeX
        self._usate: set[str] = set()

    def registra(self, titolo: str) -> str:
        """Registra un titolo e restituisce la sua etichetta LaTeX."""
        base = ancora_github(titolo)
        volte = self._contati.get(base, 0)
        self._contati[base] = volte + 1
        ancora = base if volte == 0 else f"{base}-{volte}"
        etichetta = self._etichetta_libera(ancora)
        self._etichette[ancora] = etichetta
        return etichetta

    def etichetta(self, ancora: str) -> Optional[str]:
        """L'etichetta di un'ancora del Markdown, se un titolo la definisce."""
        return self._etichette.get(ancora)

    def _etichetta_libera(self, ancora: str) -> str:
        # In un'etichetta LaTeX meglio solo ASCII semplice: le lettere
        # accentate perdono l'accento, e se due ancore diventano uguali la
        # seconda prende un numero.
        pulita = re.sub(r"[^a-z0-9-]", "", ascii_semplice(ancora)) or "titolo"
        etichetta = f"{self._prefisso}:{pulita}"
        n = 2
        while etichetta in self._usate:
            etichetta = f"{self._prefisso}:{pulita}-{n}"
            n += 1
        self._usate.add(etichetta)
        return etichetta
