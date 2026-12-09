# I caratteri della documentazione

Stanno qui perché chi compila non debba installarli: `comune/caratteri.tex`
li carica da questa cartella. Sono tutti sotto la SIL Open Font License 1.1,
che permette di distribuirli insieme al documento (il testo di ciascuna è
nel file `OFL-*` accanto).

| File | Carattere | Da dove | Modifiche |
|---|---|---|---|
| `SourceSerif4-*.otf` | Source Serif 4 (Adobe), il testo | pacchetto npm `source-serif` 4.5.1, cartella `OTF` | nessuna |
| `Inter-*.otf`, `InterDisplay-*.otf` | Inter 4.0 (The Inter Project Authors), titoli ed etichette | il pacchetto `fonts-inter` 4.0 | riportati a 1000 unità per quadratone con `fontTools` (`scale_upem`): con le 2048 originali LuaLaTeX scrive nel PDF larghezze che i lettori di testo prendono per spazi («D u e  c o m a n d i»), e la ricerca nel PDF non trova i titoli |
| `IBMPlexMono-*.ttf` | IBM Plex Mono (IBM), il codice | pacchetto npm `@ibm/plex-mono` 2.5.0, `fonts/complete/woff2` | solo decompressi da WOFF2 a TrueType (`fontTools`), tabelle invariate |

Se si cambia un carattere, si cambia anche `comune/caratteri.tex` e la
tabella qui sopra.
