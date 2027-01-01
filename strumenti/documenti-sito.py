#!/usr/bin/env python3
"""I file della pagina Documentazione del sito, dall'app e da questo repository.

PERCHE' ESISTE
La pagina Documentazione del sito offre la User guide, le quattro guide
degli artefatti in PDF e gli originali dei Markdown che l'agente legge: chi
li ha toccati o cancellati per sbaglio li rimette com'erano. I file vengono
da due repository (i PDF da qui, i Markdown dall'app) e l'elenco dei
Markdown e' quello dell'agente, letto da dashboard/agente/guide.py: copiato a
mano, resterebbe indietro alla prima guida nuova.

USO (dalla radice di questo repository, dopo `make`)
    python3 strumenti/documenti-sito.py APP SITO
    make sito APP=… SITO=…

Scrive nella cartella del sito:
    public/docs/lyra-user-guide.pdf          la User guide
    public/docs/lyra-guide-<artefatto>.pdf   le guide degli artefatti
    public/docs/agent/<percorso>             i Markdown dell'agente
    public/docs/lyra-agent-guides.zip        gli stessi, con le loro cartelle
    src/content/documenti.json               l'elenco, che la pagina legge

Un file uguale a quello che c'e' gia' non si riscrive: una nuova esportazione
cambia nel sito solo cio' che e' cambiato davvero. Serve qpdf: prepara i PDF
(--linearize: la prima pagina si vede prima che il file sia scaricato tutto;
--deterministic-id: lo stesso PDF da' sempre lo stesso file) e ne legge i
segnalibri, da cui l'elenco prende la pagina di ogni capitolo.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from md_latex.guide import GUIDE_PDF                     # noqa: E402

RADICE = Path(__file__).resolve().parent.parent
CARTELLA_PUBBLICA = Path("public/docs")
ELENCO = Path("src/content/documenti.json")

# Le guide in PDF sulla pagina del sito, in italiano come il sito: la parola
# della scheda e che cosa c'e' dentro. Le guide sono in inglese, come i
# Markdown da cui nascono (strumenti/md_latex/guide.py).
GUIDE_IT: dict[str, tuple[str, str]] = {
    "guide-strategies": ("Strategie",
                         "Il contratto, il descrittore, l'allocatore, le uscite e il live; "
                         "e le strategie disegnate come grafo di nodi."),
    "guide-overlays": ("Overlay",
                       "Quanta esposizione dell'ensemble tenere: il contratto, un esempio che "
                       "funziona, la manutenzione e i dati esterni."),
    "guide-weight-modes": ("Weight mode",
                           "Come un progetto pesa i suoi stream: il contratto, gli import "
                           "ammessi, un esempio, la validazione."),
    "guide-metrics": ("Metriche",
                      "Un numero o un grafico sull'equity di uno stream o di un ensemble: "
                      "le serie, i dati del sistema, gli esempi."),
}

# A che cosa serve ogni guida dell'agente, in italiano: la pagina del sito e'
# in italiano, il registro dell'agente lo dice in inglese.
USO_IT: dict[str, str] = {
    "strategy": "scrivere una strategia in Python",
    "strategy_blueprint": "disegnare una strategia come grafo di nodi (blueprint)",
    "weights": "scrivere un weight mode dell'ensemble",
    "overlay": "scrivere un overlay di esposizione",
    "metric": "scrivere una metrica (numero o grafico)",
    "indicator": "scrivere un indicatore del grafico",
    "regime": "i regimi: regole, mercati e chi scrive cosa",
    "regime_rule": "scrivere una market rule (Settings › Market rules › Rules)",
    "data_category": "creare una categoria di dati con la fonte che la scarica",
}


def guide_dell_agente(app: Path) -> dict[str, tuple[str, str]]:
    """Il registro GUIDE di dashboard/agente/guide.py, letto senza importarlo.

    Importarlo vorrebbe dire importare l'app; il registro e' un dizionario di
    costanti, e ast lo legge così com'e'.
    """
    sorgente = (app / "dashboard" / "agente" / "guide.py").read_text(encoding="utf-8")
    for nodo in ast.parse(sorgente).body:
        bersaglio = getattr(nodo, "target", None) or (getattr(nodo, "targets", None) or [None])[0]
        if getattr(bersaglio, "id", None) == "GUIDE":
            return ast.literal_eval(nodo.value)
    raise SystemExit("      dashboard/agente/guide.py: il registro GUIDE non c'e' più")


def _pagine(nome: str) -> int | None:
    """Le pagine di un PDF appena compilato, dal log di LaTeX."""
    log = RADICE / f"{nome}.log"
    if not log.is_file():
        return None
    m = re.search(r"Output written on \S+ \((\d+) pages?", log.read_text(errors="replace"))
    return int(m.group(1)) if m else None


def _scrivi_se_diverso(dest: Path, dati: bytes) -> bool:
    if dest.is_file() and dest.read_bytes() == dati:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(dati)
    return True


def _capitoli(pdf: Path) -> dict[str, int]:
    """«4.1.4 Running on the live bars» -> 48: i segnalibri di un PDF, con la pagina a cui portano.

    Gli articoli del sito rimandano a una guida con il titolo del capitolo. Il
    numero e la pagina si spostano quando la guida cresce, e vengono da qui.
    """
    uscita = subprocess.run(["qpdf", "--json=2", "--json-key=pages", "--json-key=outlines",
                             str(pdf)], check=True, capture_output=True).stdout
    dati = json.loads(uscita)
    pagina = {p["object"]: p["pageposfrom1"] for p in dati["pages"]}
    capitoli: dict[str, int] = {}

    def aggiungi(voci: list[dict]) -> None:
        for voce in voci:
            dest = voce["dest"]["/D"] if isinstance(voce["dest"], dict) else voce["dest"]
            capitoli[voce["title"]] = pagina[dest[0]]
            aggiungi(voce["kids"])

    aggiungi(dati["outlines"])
    return capitoli


def _pdf_per_il_web(sorgente: Path) -> bytes:
    """Il PDF linearizzato da qpdf."""
    with tempfile.TemporaryDirectory() as tmp:
        uscita = Path(tmp) / "web.pdf"
        subprocess.run(["qpdf", "--linearize", "--deterministic-id",
                        str(sorgente), str(uscita)], check=True)
        return uscita.read_bytes()


def _zip_guide(app: Path, percorsi: list[str], precedente: Path) -> bytes:
    """I Markdown dell'agente in uno zip, con le loro cartelle.

    Se lo zip che c'e' ha gli stessi file con gli stessi contenuti, resta
    quello: le date dentro uno zip nuovo lo renderebbero diverso a ogni
    esportazione.
    """
    contenuti = {p: (app / p).read_bytes() for p in percorsi}
    if precedente.is_file():
        with zipfile.ZipFile(precedente) as z:
            if sorted(z.namelist()) == sorted(contenuti) and \
                    all(z.read(p) == c for p, c in contenuti.items()):
                return precedente.read_bytes()
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p, c in contenuti.items():
            z.writestr(p, c)
    return memoria.getvalue()


def main() -> int:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if not shutil.which("qpdf"):
        sys.exit("      serve qpdf (apt install qpdf)")
    app, sito = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if not (sito / "public").is_dir() or not (sito / "src" / "content").is_dir():
        sys.exit(f"      {sito}: non e' la cartella del sito (manca public/ o src/content/)")
    pubblica = sito / CARTELLA_PUBBLICA
    scritti: list[str] = []

    def metti(rel: Path, dati: bytes) -> int:
        if _scrivi_se_diverso(sito / rel, dati):
            scritti.append(str(rel))
        return len(dati)

    # --- la User guide e le guide degli artefatti
    manuale = RADICE / "user-guide.pdf"
    if not manuale.is_file():
        sys.exit("      manca user-guide.pdf: prima `make`")
    elenco: dict = {
        "guidaUtente": {
            "file": "/docs/lyra-user-guide.pdf", "titolo": "User guide",
            "pagine": _pagine("user-guide"), "capitoli": _capitoli(manuale),
            "byte": metti(CARTELLA_PUBBLICA / "lyra-user-guide.pdf", _pdf_per_il_web(manuale)),
        },
        "guide": [],
        "agente": [],
    }
    for guida in GUIDE_PDF:
        pdf = RADICE / f"{guida.nome}.pdf"
        if not pdf.is_file():
            sys.exit(f"      manca {pdf.name}: prima `make guide`")
        nome_web = f"lyra-{guida.nome}.pdf"
        if guida.nome not in GUIDE_IT:
            print(f"      avviso: «{guida.nome}» non ha la scheda italiana (GUIDE_IT): "
                  f"la pagina mostra il titolo inglese")
        etichetta, descrizione = GUIDE_IT.get(guida.nome, (guida.nome_breve, guida.nome_breve))
        elenco["guide"].append({
            "file": f"/docs/{nome_web}", "titolo": guida.nome_breve,
            "etichetta": etichetta, "descrizione": descrizione,
            "pagine": _pagine(guida.nome), "capitoli": _capitoli(pdf),
            "fonti": [f.percorso for f in guida.fonti],
            "byte": metti(CARTELLA_PUBBLICA / nome_web, _pdf_per_il_web(pdf)),
        })

    # --- i Markdown dell'agente
    registro = guide_dell_agente(app)
    percorsi: list[str] = []
    for chiave, (percorso, uso) in registro.items():
        dati = (app / percorso).read_bytes()
        percorsi.append(percorso)
        if chiave not in USO_IT:
            print(f"      avviso: «{chiave}» non ha la descrizione italiana (USO_IT): "
                  f"la pagina mostra quella inglese")
        elenco["agente"].append({
            "chiave": chiave, "percorso": percorso,
            "file": f"/docs/agent/{percorso}",
            "uso": USO_IT.get(chiave, uso), "usoEn": uso,
            "righe": dati.count(b"\n") + (0 if dati.endswith(b"\n") else 1),
            "sha256": hashlib.sha256(dati).hexdigest(),
            "byte": metti(CARTELLA_PUBBLICA / "agent" / percorso, dati),
        })
    # Una guida uscita dal registro esce anche dal sito.
    cartella_agente = pubblica / "agent"
    for vecchio in sorted(cartella_agente.rglob("*")) if cartella_agente.is_dir() else []:
        rel = vecchio.relative_to(cartella_agente).as_posix()
        if vecchio.is_file() and rel not in percorsi:
            vecchio.unlink()
            scritti.append(f"(tolto) {CARTELLA_PUBBLICA / 'agent' / rel}")
    rel_zip = CARTELLA_PUBBLICA / "lyra-agent-guides.zip"
    elenco["pacchettoAgente"] = {
        "file": "/docs/lyra-agent-guides.zip",
        "byte": metti(rel_zip, _zip_guide(app, percorsi, sito / rel_zip)),
    }

    testo = json.dumps(elenco, ensure_ascii=False, indent=2) + "\n"
    metti(ELENCO, testo.encode("utf-8"))
    for s in scritti:
        print(f"      scritto   {s}")
    print(f"      {len(scritti)} file cambiati nel sito "
          f"(User guide, {len(elenco['guide'])} guide, {len(percorsi)} Markdown, zip, elenco)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
