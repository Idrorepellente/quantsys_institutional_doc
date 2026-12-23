# I caratteri della documentazione

Stanno qui perché chi compila non debba installarli: `comune/caratteri.tex`
li carica da questa cartella. Sono tutti sotto la SIL Open Font License 1.1,
che permette di distribuirli insieme al documento (il testo di ciascuna è
nel file `OFL-*` accanto).

| File | Carattere | Da dove | Modifiche |
|---|---|---|---|
| `SourceSerif4-*.otf` | Source Serif 4 (Adobe), il testo | pacchetto npm `source-serif` 4.5.1, cartella `OTF` | nessuna |
| `Geist-*.ttf`, `GeistMono-*.ttf` | Geist e Geist Mono (Vercel, con Basement.studio), i caratteri dell'app: titoli, etichette e codice | pacchetto npm `geist` 1.10.0, `dist/fonts/geist-sans` e `geist-mono` | nessuna |

Se si cambia un carattere, si cambia anche `comune/caratteri.tex` e la
tabella qui sopra.
