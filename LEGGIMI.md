# Documentazione di Lyra

Tre guide, quattro guide degli artefatti, un progetto LaTeX.

| File | Che cos'è | A chi serve |
|---|---|---|
| `guida-sviluppatore.pdf` | Architettura, motore quantitativo, estensioni, rilascio. In italiano | A chi deve **modificare** Lyra |
| `user-guide.pdf` | La *User guide*, il manuale utente: che cosa fa ogni schermata e in quale ordine si usano. In inglese, come l'applicazione | A chi deve **usare** Lyra |
| `guida-rilascio.pdf` | *Dalla build al rilascio*: preparare il computer, costruire e provare l'installer, distribuirlo, pubblicare ogni aggiornamento, che cosa fare quando qualcosa si ferma. In italiano | A chi **costruisce e distribuisce** Lyra |
| `guide-strategies.pdf`, `guide-overlays.pdf`, `guide-weight-modes.pdf`, `guide-metrics.pdf` | Le guide per scrivere gli artefatti: le stesse che l'agente legge, generate dai Markdown dell'app. In inglese, come i Markdown | A chi **scrive** strategie, overlay, weight mode e metriche |

## Compilare

```
make                 # tutti i PDF
make sviluppatore    # solo la guida
make user            # solo la User guide (anche: make utente)
make rilascio        # solo «Dalla build al rilascio»
make guide           # solo le quattro guide degli artefatti
make guide-md APP=/percorso/dell/app   # le loro sorgenti, dai Markdown dell'app
make sito APP=/percorso/dell/app SITO=/percorso/del/sito   # i file della pagina Documentazione
make figure          # ogni figura TikZ in un PDF ritagliato, per vederla sola
make controlla       # ASCII nei listati, riferimenti rotti, righe troppo lunghe
make citazioni APP=/percorso/dell/app   # codice citato, righe delle tabelle, guide degli artefatti: contro l'app
make guarda          # ricompila a ogni salvataggio
make pulisci         # toglie gli intermedi, tiene i PDF
```

Serve una TeX Live con `latexmk`. Nient'altro: niente Python per compilare,
niente `--shell-escape`, nessun font da installare. È il motivo per cui il
codice è composto con `listings` e non con `minted`.

### Due lingue, un preambolo

La guida dello sviluppatore è in italiano, la User guide in inglese
britannico; il preambolo in `comune/` è lo stesso. La lingua la sceglie il
file principale prima di includerlo:

```
\newcommand{\lyraLingua}{english}   % in user-guide.tex
\input{comune/preambolo}
```

Senza quella riga il documento è in italiano. La scelta decide babel, le
parole che le macro scrivono da sole (`\vediCap` scrive «capitolo» o
«Chapter») e il controllo della sillabazione qui sotto, che vale solo per
l'italiano. I titoli dei riquadri (`nota`, `attenzione`…) si scrivono a mano
nella lingua del documento.

### Se l'italiano non viene sillabato

I pacchetti `babel-italian` e i pattern di sillabazione italiani non sono in
tutte le installazioni. Il preambolo se la cava comunque — babel costruisce la
lingua dal proprio file `.ini` — ma **la sillabazione sta nel formato, non nel
pacchetto**: se manca, il testo viene spezzato con le regole inglesi e si vede.
Il log lo segnala con un avviso `Package lyra Warning`.

Per rimediare:

```
tlmgr install hyphen-italian babel-italian   # TeX Live completa
apt install texlive-lang-italian             # Debian / Ubuntu
fmtutil-sys --byfmt pdflatex                 # poi, in entrambi i casi
```

## Come è organizzato

```
comune/        preambolo, colori, stili, macro: condivisi da tutti i documenti
artefatti/     le sorgenti GENERATE delle guide degli artefatti (non si toccano)
sviluppatore/  un capitolo per cartella, un file per sezione
user/          la User guide: un capitolo per cartella, in 00-chapter.tex
rilascio/      «Dalla build al rilascio»: come sviluppatore/
figure/tikz/   i disegni, uno per file
figure/schermate/  le immagini dell'applicazione
strumenti/     script di servizio (vedi sotto)
```

Il file `00-capitolo.tex` di ogni cartella contiene **solo** il titolo del
capitolo e l'elenco delle sue sezioni: nessun testo. Così si sposta una
sezione spostando un file, e due persone scrivono due sezioni dello stesso
capitolo senza toccare lo stesso file.

## Gli strumenti

| Script | A che serve |
|---|---|
| `strumenti/controlla-ascii.py` | Trova i caratteri non ASCII nei blocchi di codice, che fermano la compilazione con un messaggio che non dice dove |
| `strumenti/analizza-log.py` | Dice **quale file** ha prodotto ogni riga troppo lunga: il log di LaTeX non lo dice |
| `strumenti/genera-rotte.py` | Rigenera la tabella delle rotte HTTP leggendo il sorgente del progetto (`dashboard/`, sottocartelle comprese: le aree di `dashboard/routes/`) |
| `strumenti/controlla-citazioni.py` | Cerca ogni blocco `codiceInterno` nel file dell'app che cita, alla riga detta: OK, SPOSTATO (`--correggi` aggiorna il numero), CAMBIATO, ASSENTE, SENZA FILE |
| `strumenti/conta-righe.py` | Riconta le righe dei file dell'app elencati nelle tabelle delle guide e delle prove (`--correggi` le riscrive) |
| `strumenti/genera-guide.py` | Genera le guide degli artefatti dai Markdown dell'app (`--controlla` dice se un PDF è indietro); il convertitore è in `strumenti/md_latex/` |
| `strumenti/documenti-sito.py` | Mette nel sito la User guide, le guide degli artefatti, i Markdown dell'agente e l'elenco che la pagina Documentazione legge |

La tabella delle rotte nel capitolo di riferimento è **generata**, non
trascritta. Si aggiorna con:

```
python3 strumenti/genera-rotte.py /percorso/del/progetto
```

Se i numeri in fondo alla tabella non coincidono con quelli del progetto che
si ha davanti, la tabella è vecchia.

Il codice citato si controlla con `make citazioni APP=/percorso/del/progetto`.
Un blocco può accorciare il codice con una riga `...` (o `# [...]`), con i
puntini dentro una riga (vale l'inizio) e con una nota in coda `# <-- ...`; le
lettere accentate e i filetti del sorgente si confrontano con la loro
traslitterazione ASCII. Un blocco che non cita un file (un esempio da
scrivere, un'uscita) ha il terzo argomento vuoto o è `console`.

## Le guide degli artefatti

Strategie, overlay, weight mode e metriche si scrivono seguendo i Markdown
dell'app: `strategies/GUIDE_STRATEGIE_CUSTOM.md` (con
`GUIDE_STRATEGIE_BLUEPRINT.md` per le strategie a nodi),
`overlays/OVERLAY_TEMPLATE.md`, `weights/WEIGHT_MODE_TEMPLATE.md`,
`metrics/METRIC_TEMPLATE.md`. Sono anche quello che l'agente legge prima di
scrivere un artefatto. I quattro PDF `guide-*.pdf` ne sono la versione da
leggere, impaginata come le altre guide: **stesso testo, generato**, non
riscritto. Quale Markdown va in quale PDF, con titolo e copertina, lo dice
`strumenti/md_latex/guide.py`.

Le sorgenti generate stanno in `artefatti/` e `guide-*.tex`, e sono nel
repository: per compilare basta TeX. Per rigenerarle serve Python 3 con
markdown-it-py (`pip install markdown-it-py`):

```
make guide-md APP=/percorso/dell/app   # dai Markdown alle sorgenti
make guide                              # dalle sorgenti ai PDF
```

**Si corregge il Markdown dell'app, mai il `.tex` generato**: la generazione
dopo lo riscriverebbe. `make citazioni` dice quando un PDF non corrisponde
più al suo Markdown. Un carattere non ASCII che il convertitore non conosce
ferma la generazione con il suo nome Unicode: si aggiunge alle tabelle di
`strumenti/md_latex/testo.py`.

Dal Markdown al PDF: `#` è il capitolo d'apertura (senza numero, con il testo
che dice che cos'è l'artefatto), `##` un capitolo, `###` una sezione, `####`
una sottosezione; un titolo che ha già il suo numero («1. Create the folder»)
non ne prende un altro. Le citazioni `>` sono riquadri (quelli che cominciano
con WARNING hanno il colore di `attenzione`), i blocchi di codice hanno il
nome del linguaggio come titolo, i collegamenti interni `#…` portano al
titolo giusto anche nel PDF. L'indice `## Contents` del Markdown non si
riporta: il PDF ha il suo. Gli stili in più che servono a un Markdown sono in
`comune/stile-md.tex`.

## Il sito

La pagina Documentazione del sito offre la User guide, le quattro guide
degli artefatti e gli originali dei Markdown che l'agente legge (per chi li
ha toccati o cancellati per sbaglio e li vuole rimettere com'erano). Dopo
`make`:

```
make sito APP=/percorso/dell/app SITO=/percorso/del/sito
```

scrive i PDF in `public/docs/` (linearizzati con qpdf, se c'è), i Markdown in
`public/docs/agent/` con le loro cartelle e in uno zip, e l'elenco in
`src/content/documenti.json`. L'elenco dei Markdown è quello dell'agente,
letto da `dashboard/agent_guide.py`: una guida nuova entra nella pagina alla
prossima esportazione. Un file uguale a quello che c'è non si riscrive.

## Tre regole per chi scrive

1. **Nei blocchi di codice solo ASCII.** `listings` non sopporta UTF-8 nel
   corpo di un listato e l'errore indica un file intermedio, non il sorgente.
   Per citare un commento in italiano c'è l'ambiente `commento`, che è testo
   normale. `make controlla` segnala le violazioni.

2. **Dentro una figura TikZ si usa `\codT`, non `\cod`.** `\cod` è una
   `tcolorbox`, cioè una figura annidata: rompe lo stato di quella esterna e
   l'errore salta fuori sul nodo *successivo*.

3. **Un percorso lungo si scrive `\percorsoHTTP{}` o `\file{}`, non `\cod{}`.**
   `\cod` è una scatola indivisibile: in una colonna stretta sborda nel
   margine e non c'è niente che TeX possa fare.

## I quattro riquadri

| Ambiente | Significa |
|---|---|
| `nota` | Un chiarimento utile ma non necessario |
| `perche` | La ragione di una scelta che, vista da fuori, sembrerebbe potersi fare diversamente |
| `pratica` | Cosa fare, passo per passo |
| `attenzione` | Qui si rompe qualcosa: dati persi, denaro movimentato, o un errore che si scopre settimane dopo |

Sono quattro e devono restare quattro. Un documento con nove tipi di riquadro
è un documento in cui nessun riquadro significa qualcosa.

## Le schermate

Sono state fatte su un'installazione con **dati di esempio** generati al
calcolatore — non prezzi reali, non risultati di strategie. Il manuale lo dice
in apertura. Per rifarle serve una copia del progetto con dei dati dentro e
un browser pilotato da Playwright.
