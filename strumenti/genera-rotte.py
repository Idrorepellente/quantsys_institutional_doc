#!/usr/bin/env python3
"""Genera la tabella di riferimento delle rotte HTTP della dashboard.

PERCHE' E' GENERATA E NON SCRITTA A MANO
Sono centinaia di percorsi su decine di moduli. Una tabella trascritta a mano
e' vera il giorno in cui la si scrive e falsa tre settimane dopo, e una tabella di
riferimento falsa e' peggio di una tabella assente: la si consulta invece di
leggere il codice.

Qui si rilegge il sorgente e si riscrive il file .tex. Se il numero in fondo
alla tabella non coincide con quello che si trova nel progetto, la tabella e'
vecchia: si rilancia questo script.

USO
    python3 strumenti/genera-rotte.py /percorso/del/progetto
    python3 strumenti/genera-rotte.py            # prova ../progetto e ../app

Scrive:  sviluppatore/09-riferimento/rotte-generate.tex
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROTTA = re.compile(r'@(?:app|bp)\.route\(\s*(["\'])(?P<path>.*?)\1(?P<rest>[^)]*)\)')
METODI = re.compile(r"methods\s*=\s*\[(?P<m>[^\]]*)\]")
DEF = re.compile(r"\s*def\s+(\w+)")

# Le cartelle di dashboard/ che non contengono rotte da elencare.
FUORI = {"electron", "static", "templates", "__pycache__"}

# L'ordine in cui i moduli compaiono nella tabella: lo stesso in cui
# create_app() li monta, cosi' la tabella si legge accanto alla figura
# dell'assemblaggio. Le aree di dashboard/routes/ vengono prima, nell'ordine
# di AREE (dashboard/routes/__init__.py); le estensioni ui_ext_* dopo i
# blueprint, in ordine alfabetico come le carica create_app(); in fondo le
# due rotte che scripts/run_dashboard.py aggiunge per l'accesso locale.
BLUEPRINT = ["studio.py", "community.py", "marketplace_routes.py",
             "agent.py", "obiettivo/rotte.py", "fedelta_manuale.py",
             "genetic.py", "auth.py"]
IN_FONDO = ["accesso_locale.py"]

TITOLI = {
    "studio.py": "studio.py --- blueprint \\cod{studio}",
    "community.py": "community.py --- blueprint \\cod{community}",
    "marketplace_routes.py": "marketplace\\_routes.py --- sul blueprint \\cod{community}",
    "agent.py": "agent.py --- blueprint \\cod{agent}",
    "obiettivo/rotte.py": "obiettivo/rotte.py --- sul blueprint \\cod{agent}",
    "fedelta_manuale.py": "fedelta\\_manuale.py --- blueprint \\cod{fedelta\\_manuale}",
    "genetic.py": "genetic.py --- blueprint \\cod{genetic}",
    "auth.py": "auth.py --- dentro \\cod{init\\_auth(app)}",
    "accesso_locale.py": "accesso\\_locale.py --- dentro \\cod{proteggi(app)}, all'avvio locale",
}
ESTENSIONI = {
    "barre_live": "barre del live", "cartella": "la cartella di Lyra",
    "datafeed": "il feed dell'order flow", "esporta": "esportazione",
    "import": "Import di Studio", "obsolete": "strategie obsolete",
    "stream_vuoti": "stream vuoti",
}


def aree(radice: pathlib.Path) -> list[str]:
    """Le aree di dashboard/routes/ nell'ordine di AREE."""
    init = radice / "dashboard" / "routes" / "__init__.py"
    if not init.is_file():
        return []
    m = re.search(r"AREE\s*=\s*\((?P<a>[^)]*)\)", init.read_text(encoding="utf-8"))
    return [f"routes/{n.strip()}.py" for n in (m.group("a").split(",") if m else []) if n.strip()]


def titolo(nome: str) -> str:
    if nome in TITOLI:
        return TITOLI[nome]
    if nome.startswith("routes/"):
        area = nome[len("routes/"):-3]
        return f"{esc(nome)} --- area \\cod{{{esc(area)}}}"
    if nome.startswith("ui_ext_"):
        chi = nome[len("ui_ext_"):-3]
        coda = f", {ESTENSIONI[chi]}" if chi in ESTENSIONI else ""
        return f"{esc(nome)} --- estensione v2{coda}"
    return esc(nome)


def esc(t: str) -> str:
    for a, b in (("\\", r"\textbackslash{}"), ("_", r"\_"), ("&", r"\&"),
                 ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("{", r"\{"), ("}", r"\}"), ("^", r"\textasciicircum{}"),
                 ("~", r"\textasciitilde{}")):
        t = t.replace(a, b)
    return t


def spezzabile(t: str) -> str:
    """Un percorso lungo deve poter andare a capo: senza, la colonna straborda
    e LaTeX lo segnala come overfull hbox invece di spezzarlo. Si spezza dopo
    le barre e dopo i trattini bassi (source_template, i nomi delle funzioni)."""
    return esc(t).replace("/", r"/\allowbreak ").replace(r"\_", r"\_\allowbreak{}")


def raccogli(radice: pathlib.Path) -> list[dict]:
    fuori = []
    base = radice / "dashboard"
    for f in sorted(base.rglob("*.py")):
        rel = f.relative_to(base)
        if FUORI & set(rel.parts[:-1]):
            continue
        testo = f.read_text(encoding="utf-8", errors="replace")
        righe = testo.split("\n")
        for i, riga in enumerate(righe):
            m = ROTTA.search(riga)
            if not m:
                continue
            met = METODI.search(m.group("rest"))
            metodi = ([x.strip().strip("\"'") for x in met.group("m").split(",")]
                      if met else ["GET"])
            funzione = ""
            for j in range(i + 1, min(i + 6, len(righe))):
                d = DEF.match(righe[j])
                if d:
                    funzione = d.group(1)
                    break
                if "@" not in righe[j] and righe[j].strip():
                    break
            fuori.append({"file": rel.as_posix(), "path": m.group("path"),
                          "methods": metodi, "fn": funzione, "line": i + 1})
    return fuori


def main() -> int:
    qui = pathlib.Path(__file__).resolve().parent.parent
    if len(sys.argv) > 1:
        radice = pathlib.Path(sys.argv[1]).resolve()
    else:
        for tent in (qui.parent / "progetto", qui.parent / "app"):
            if (tent / "dashboard").is_dir():
                radice = tent
                break
        else:
            print("Non trovo il progetto. Passalo come argomento.", file=sys.stderr)
            return 2
    if not (radice / "dashboard").is_dir():
        print(f"{radice} non contiene dashboard/", file=sys.stderr)
        return 2

    rotte = raccogli(radice)

    # Un percorso, una riga: i metodi dichiarati in funzioni diverse si uniscono.
    per_file: dict[str, dict[str, dict]] = {}
    for r in rotte:
        voce = per_file.setdefault(r["file"], {}).setdefault(
            r["path"], {"methods": set(), "fn": set(), "line": r["line"]})
        voce["methods"].update(r["methods"])
        if r["fn"]:
            voce["fn"].add(r["fn"])

    out = [
        "% ===========================================================================",
        "%  GENERATO DA strumenti/genera-rotte.py --- non modificare a mano.",
        "%  Per aggiornarlo:  python3 strumenti/genera-rotte.py /percorso/del/progetto",
        "% ===========================================================================",
        "",
    ]
    totale = 0
    estensioni = sorted(n for n in per_file if n.startswith("ui_ext_"))
    ordine = aree(radice) + BLUEPRINT + estensioni + IN_FONDO
    ordinati = ordine + sorted(set(per_file) - set(ordine))
    for nome in ordinati:
        voci = per_file.get(nome)
        if not voci:
            continue
        out.append(r"\subsection{%s}" % titolo(nome))
        out.append(r"\begin{longtable}{@{}L{17mm}L{74mm}L{45mm}@{}}")
        out.append(r"\toprule")
        out.append(r"\textbf{Metodi} & \textbf{Percorso} & \textbf{Funzione} \\")
        out.append(r"\midrule\endfirsthead")
        out.append(r"\toprule")
        out.append(r"\textbf{Metodi} & \textbf{Percorso} & \textbf{Funzione} \\")
        out.append(r"\midrule\endhead")
        for i, (percorso, v) in enumerate(sorted(voci.items())):
            met = " ".join(sorted(v["methods"],
                                  key=lambda m: ["GET", "POST", "PUT",
                                                 "DELETE"].index(m)
                                  if m in ("GET", "POST", "PUT", "DELETE") else 9))
            fn = ", ".join(sorted(v["fn"])) or "---"
            riga = (r"\rigaTenue " if i % 2 else "")
            out.append(f"{riga}{{\\scriptsize\\sffamily {met}}} & "
                       f"{{\\ttfamily\\scriptsize {spezzabile(percorso)}}} & "
                       f"{{\\ttfamily\\scriptsize {spezzabile(fn)}}} \\\\")
            totale += 1
        out.append(r"\bottomrule")
        out.append(r"\end{longtable}")
        out.append("")

    out.append(r"\begin{nota}{Quanti sono}")
    out.append(f"Questa tabella elenca \\num{{{totale}}} percorsi distinti, "
               f"da \\num{{{len(rotte)}}} decoratori \\cod{{@route}} su "
               f"\\num{{{len(per_file)}}} moduli. Se i numeri non coincidono con "
               r"quelli del progetto che si ha davanti, la tabella è vecchia: "
               r"si rigenera con \file{strumenti/genera-rotte.py}.")
    out.append(r"\end{nota}")

    dest = qui / "sviluppatore" / "09-riferimento" / "rotte-generate.tex"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"      {totale} percorsi, {len(rotte)} decoratori, "
          f"{len(per_file)} moduli -> {dest.relative_to(qui)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
