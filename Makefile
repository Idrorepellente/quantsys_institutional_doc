# ===========================================================================
#  Lyra — documentazione
# ===========================================================================
#
#    make                 compila tutti i PDF: le tre guide e le quattro degli
#                         artefatti
#    make sviluppatore    solo la guida dello sviluppatore (in italiano)
#    make user            solo la User guide, il manuale utente (in inglese);
#                         `make utente' fa la stessa cosa
#    make rilascio        solo «Dalla build al rilascio» (in italiano)
#    make guide           solo le quattro guide degli artefatti (in inglese):
#                         strategie, overlay, weight mode, metriche
#    make guide-md APP=…  rigenera i sorgenti di quelle quattro dai Markdown
#                         dell'app (serve Python 3 con markdown-it-py)
#    make figure          compila le figure TikZ una per una (per vederle sole)
#    make sito APP=… SITO=…  mette nella cartella del sito i file della pagina
#                         Documentazione: User guide, guide degli artefatti,
#                         Markdown dell'agente e il loro elenco
#    make guarda          ricompila a ogni salvataggio
#    make tabelle APP=…   rigenera dal codice dell'app la mappa dei pacchetti e
#                         le rotte del riferimento (serve Python 3)
#    make citazioni APP=… confronta con il codice dell'app le citazioni, le
#                         righe delle guide del progetto e le guide degli
#                         artefatti con i loro Markdown (serve Python 3)
#    make pulisci         toglie i file intermedi, tiene i PDF
#    make pulisci-tutto   toglie anche i PDF
#
#  Serve: una TeX Live (o MiKTeX) con latexmk e LuaLaTeX. Nient'altro — niente
#  Python, niente --shell-escape, nessun carattere da installare: Source Serif
#  4, Geist e Geist Mono stanno in comune/caratteri/ (anche le guide degli
#  artefatti: i loro sorgenti generati sono nel repository). È il motivo per cui
#  il codice è composto con listings e non con minted: una documentazione che
#  non compila sulla macchina di chi la riceve non è documentazione.
# ===========================================================================

LATEXMK  := latexmk
OPZIONI  := -lualatex -interaction=nonstopmode -halt-on-error -file-line-error

DOCUMENTI := guida-sviluppatore user-guide guida-rilascio
PDF       := $(addsuffix .pdf, $(DOCUMENTI))

# Le guide degli artefatti: il testo è quello dei Markdown dell'app, generato
# in artefatti/ da strumenti/genera-guide.py (quali Markdown in quale PDF:
# strumenti/md_latex/guide.py).
GUIDE     := guide-strategies guide-overlays guide-weight-modes guide-metrics
PDF_GUIDE := $(addsuffix .pdf, $(GUIDE))

# Ricompila quando cambia QUALUNQUE sorgente, non solo il file principale:
# latexmk da solo non sa che guida-sviluppatore.tex dipende da sessanta file
# sotto sviluppatore/.
SORGENTI := $(shell find comune sviluppatore user rilascio figure -name '*.tex' 2>/dev/null)
SORGENTI_GUIDE := $(shell find comune artefatti -name '*.tex' 2>/dev/null)

.PHONY: all sviluppatore user utente rilascio guide guide-md tabelle sito figure guarda pulisci pulisci-tutto controlla ascii citazioni

# Il repository dell'app, per `make citazioni', `make guide-md' e `make sito';
# la cartella del sito, per `make sito'.
APP  ?= ../app
SITO ?= ../sito

all: $(PDF) $(PDF_GUIDE)

sviluppatore: guida-sviluppatore.pdf
user:         user-guide.pdf
utente:       user-guide.pdf
rilascio:     guida-rilascio.pdf
guide:        $(PDF_GUIDE)

guida-sviluppatore.pdf: guida-sviluppatore.tex $(SORGENTI)
	@echo "  ==> guida dello sviluppatore"
	@$(LATEXMK) $(OPZIONI) $<

user-guide.pdf: user-guide.tex $(SORGENTI)
	@echo "  ==> user guide"
	@$(LATEXMK) $(OPZIONI) $<

guida-rilascio.pdf: guida-rilascio.tex $(SORGENTI)
	@echo "  ==> dalla build al rilascio"
	@$(LATEXMK) $(OPZIONI) $<

guide-%.pdf: guide-%.tex $(SORGENTI_GUIDE)
	@echo "  ==> guida: $*"
	@$(LATEXMK) $(OPZIONI) $<

# I sorgenti delle guide degli artefatti si rigenerano dai Markdown dell'app;
# poi `make guide'. A mano non si toccano: la generazione dopo li riscrive.
guide-md:
	@echo "  ==> guide degli artefatti dai Markdown di $(APP)"
	@python3 strumenti/genera-guide.py $(APP)

# Le due parti generate del riferimento: la mappa dei pacchetti, dai docstring
# dei loro __init__.py, e le rotte, dai decoratori.
tabelle:
	@echo "  ==> mappa dei pacchetti e rotte da $(APP)"
	@python3 strumenti/genera-mappa.py $(APP)
	@python3 strumenti/genera-rotte.py $(APP)

# La pagina Documentazione del sito: i PDF di qui, i Markdown dell'agente
# dall'app (l'elenco e' quello di dashboard/agente/guide.py), src/content/
# documenti.json per la pagina. Riscrive solo i file cambiati.
sito: all
	@echo "  ==> documenti per il sito in $(SITO)"
	@python3 strumenti/documenti-sito.py $(APP) $(SITO)

# Ogni figura si compila anche DA SOLA, in un PDF ritagliato: serve a vederla a
# schermo intero mentre la si corregge, senza ricompilare duecento pagine.
#
# I file in figure/tikz/ contengono SOLO il disegno — nessun \documentclass —
# perché devono poter essere inclusi nel documento. L'involucro standalone lo
# genera qui, al volo, e lo si butta subito dopo.
figure:
	@mkdir -p figure/tikz/pdf
	@for f in figure/tikz/*.tex; do \
	  n=$$(basename "$$f" .tex); \
	  printf '%s\n' \
	    '\documentclass[border=5pt]{standalone}' \
	    '\IfFileExists{italian.ldf}{\usepackage[italian]{babel}}{\usepackage[italian,provide=*]{babel}}' \
	    '\usepackage{etoolbox}' \
	    '\input{comune/caratteri}' \
	    '\input{comune/colori}' \
	    '\input{comune/stile-codice}' \
	    '\input{comune/stile-tikz}' \
	    '\input{comune/macro}' \
	    '\begin{document}' \
	    "\\input{figure/tikz/$$n}" \
	    '\end{document}' > figure/tikz/pdf/_$$n.tex; \
	  echo "  ==> $$n"; \
	  $(LATEXMK) -lualatex -interaction=nonstopmode -halt-on-error \
	    -outdir=figure/tikz/pdf "figure/tikz/pdf/_$$n.tex" >/dev/null 2>&1 \
	    && mv "figure/tikz/pdf/_$$n.pdf" "figure/tikz/pdf/$$n.pdf" \
	    || echo "      ERRORE: vedi figure/tikz/pdf/_$$n.log"; \
	done
	@rm -f figure/tikz/pdf/_*.aux figure/tikz/pdf/_*.fdb_latexmk \
	       figure/tikz/pdf/_*.fls figure/tikz/pdf/_*.tex
	@echo "  ==> PDF delle figure in figure/tikz/pdf/"

guarda:
	@$(LATEXMK) $(OPZIONI) -pvc guida-sviluppatore.tex

# Controllo di coerenza: i riferimenti rotti non fermano la compilazione, e un
# \ref{} a un'etichetta che non esiste finisce nel PDF come "??". Qui si
# vedono.
controlla: ascii all
	@echo "  ==> riferimenti irrisolti"
	@grep -h "undefined" *.log 2>/dev/null | sort -u || echo "      nessuno"
	@echo "  ==> righe troppo lunghe (overfull > 15pt)"
	@grep -h "Overfull \\\\hbox ([0-9]\{2,\}" *.log 2>/dev/null | \
	   sed 's/^/      /' | head -20 || echo "      nessuna"
	@echo "  ==> pagine da cui esce il contenuto (overfull vbox > 5pt)"
	@grep -aoh "Overfull .vbox ([0-9.]*pt too high)" *.log 2>/dev/null | \
	   awk -F'[(p]' '$$2 + 0 > 5 { print "      " $$0; n++ } END { if (!n) print "      nessuna" }'

# I blocchi di codice devono essere in puro ASCII: un carattere accentato li
# dentro ferma la compilazione con un messaggio che indica il file .listing
# intermedio e non dice quale blocco l'ha causato. Lo script spiega anche come
# si rimedia (translitterare, oppure usare l'ambiente `commento`).
ascii:
	@echo "  ==> caratteri non ASCII nei blocchi di codice"
	@python3 strumenti/controlla-ascii.py

# Il codice citato nelle guide (l'ambiente codiceInterno, «file:riga») e le
# righe dei file elencati nelle tabelle delle guide e delle prove,
# confrontati con l'app. La mappa dei pacchetti e le rotte si rigenerano con
# `make tabelle'.
citazioni:
	@echo "  ==> codice citato"
	@python3 strumenti/controlla-citazioni.py $(APP)
	@echo "  ==> righe dei file nelle tabelle"
	@python3 strumenti/conta-righe.py $(APP)
	@echo "  ==> guide degli artefatti e loro Markdown"
	@python3 strumenti/genera-guide.py $(APP) --controlla

pulisci:
	@$(LATEXMK) -c $(DOCUMENTI) $(GUIDE) >/dev/null 2>&1 || true
	@rm -f *.aux *.bbl *.blg *.fdb_latexmk *.fls *.idx *.ilg *.ind \
	       *.lof *.log *.lot *.out *.toc *.synctex.gz *.run.xml
	@rm -rf figure/tikz/pdf
	@echo "  ==> file intermedi rimossi"

pulisci-tutto: pulisci
	@rm -f $(PDF) $(PDF_GUIDE)
	@echo "  ==> PDF rimossi"
