"""Quali Markdown dell'app diventano quale PDF, e con quale copertina.

Un PDF per artefatto, come i Markdown che l'agente legge prima di scriverlo
(dashboard/agent_guide.py, GUIDE): strategie, overlay, weight mode, metriche.
Il PDF delle strategie ha due parti, perche' una strategia si scrive in due
modi alternativi: in Python o come grafo di nodi.

Le altre guide delle strategie (GUIDE_REGIME, GUIDE_HEDGING, GUIDE_STRATEGIE_MMS,
GUIDE_VOLUME_PROFILE) sono in italiano e l'agente non le legge: restano nel
progetto come Markdown, e la guida dello sviluppatore le elenca.

I testi sono in inglese, come i Markdown e come la User guide.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Fonte:
    """Un Markdown dell'app dentro un PDF."""

    percorso: str                 # relativo alla radice dell'app
    nome: str                     # il .tex generato: artefatti/<nome>.tex
    prefisso: str                 # delle etichette dei titoli
    parte: Optional[str] = None   # titolo della parte, se il PDF ne ha più d'una


@dataclass(frozen=True)
class GuidaPdf:
    """Un PDF: il file principale, la copertina, le fonti."""

    nome: str                     # guide-<…>: il .tex principale e il PDF
    titolo: tuple[str, str]       # le due righe del titolo in copertina
    nome_breve: str               # nel piè di pagina e nei metadati del PDF
    sottotitolo: str              # sotto il titolo, in copertina
    artefatto: str                # «a strategy»: che cosa l'agente scrive con questa guida
    argomenti: str                # parole chiave del PDF
    fonti: tuple[Fonte, ...]


GUIDE_PDF: tuple[GuidaPdf, ...] = (
    GuidaPdf(
        nome="guide-strategies",
        titolo=("Writing", "strategies"),
        nome_breve="Writing strategies",
        sottotitolo="In Python or as a graph of nodes: the contract,\n"
                    "the descriptor, sizing, exits and the live run.",
        artefatto="a strategy",
        argomenti="Lyra, strategy, descriptor, signals, allocator, blueprint",
        fonti=(
            Fonte("strategies/GUIDE_STRATEGIE_CUSTOM.md", "strategies-custom",
                  "custom", parte="Strategies in code"),
            Fonte("strategies/GUIDE_STRATEGIE_BLUEPRINT.md", "strategies-blueprint",
                  "blueprint", parte="Strategies as blueprints"),
        ),
    ),
    GuidaPdf(
        nome="guide-overlays",
        titolo=("Writing", "overlays"),
        nome_breve="Writing overlays",
        sottotitolo="How much of the ensemble's exposure to keep: the\n"
                    "contract, a working example, maintenance and data.",
        artefatto="an overlay",
        argomenti="Lyra, overlay, ensemble, exposure, multipliers",
        fonti=(Fonte("overlays/OVERLAY_TEMPLATE.md", "overlays", "overlay"),),
    ),
    GuidaPdf(
        nome="guide-weight-modes",
        titolo=("Writing", "weight modes"),
        nome_breve="Writing weight modes",
        sottotitolo="How a project weights its streams: the contract,\n"
                    "the allowed imports, an example, the validation.",
        artefatto="a weight mode",
        argomenti="Lyra, weight mode, ensemble, streams, weights",
        fonti=(Fonte("weights/WEIGHT_MODE_TEMPLATE.md", "weight-modes", "weights"),),
    ),
    GuidaPdf(
        nome="guide-metrics",
        titolo=("Writing", "metrics"),
        nome_breve="Writing metrics",
        sottotitolo="A number or a chart on the equity of a stream or an\n"
                    "ensemble: the series, the system data, the examples.",
        artefatto="a metric",
        argomenti="Lyra, metric, equity, chart, KPI, CAPM",
        fonti=(Fonte("metrics/METRIC_TEMPLATE.md", "metrics", "metric"),),
    ),
)
