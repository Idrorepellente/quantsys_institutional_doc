"""Da Markdown a LaTeX, nello stile delle guide di Lyra.

Serve alle guide degli artefatti (strategie, overlay, weight mode, metriche).
I Markdown dell'app sono il riferimento che legge l'agente; i PDF di questo
repository ne sono la versione da leggere. Il testo e' quello dei Markdown,
generato e mai riscritto a mano: cosi' i due non possono divergere senza che
`make citazioni` lo dica.

    lettura      markdown-it-py (CommonMark + tabelle)
    testo.py     caratteri speciali e simboli, nei tre contesti
    ancore.py    i titoli e i collegamenti interni, come li numera GitHub
    inline.py    grassetto, corsivo, codice in linea, link, virgolette
    tabelle.py   longtable, oppure tabular dentro riquadri ed elenchi
    blocchi.py   titoli, paragrafi, elenchi, codice, riquadri
    documento.py una guida intera: panoramica, capitoli, il file principale
    guide.py     quali Markdown vanno in quale PDF

Serve Python 3.9+ con markdown-it-py (`pip install markdown-it-py`). Per
COMPILARE i PDF non serve: i .tex generati sono nel repository.
"""
