"""Scadenze: vencimientos de boletas sin cuenta (CLI + skill)."""
from .core import analizar, generar_ics, leer_csv, render_markdown

__version__ = "0.1.0"
__all__ = ["analizar", "generar_ics", "leer_csv", "render_markdown"]
