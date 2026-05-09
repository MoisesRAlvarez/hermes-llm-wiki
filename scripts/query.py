#!/usr/bin/env python3
"""
Consulta la LLM Wiki.

Uso:
    python scripts/query.py --query "termino"
    python scripts/query.py --file path/to/wiki/entities/...md
"""

import os
import sys
import re
from pathlib import Path

WIKI_PATH = Path(os.getenv("WIKI_PATH", Path.home() / "wiki")).expanduser().resolve()


def _gather_markdown_files() -> list[Path]:
    return [p for p in WIKI_PATH.rglob("*.md") if p.is_file()]


def _simple_search(query: str, files: list[Path]) -> list[tuple[Path, int]]:
    qlow = query.lower()
    results = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8").lower()
        except Exception:
            continue
        count = text.count(qlow)
        if count:
            results.append((f, count))
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def _print_excerpt(text: str, length: int = 400) -> str:
    excerpt = " ".join(text.strip().split())
    return excerpt[:length] + ("..." if len(excerpt) > length else "")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Consulta la LLM Wiki.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-q", "--query", type=str, help="Consulta libre para buscar en la wiki.")
    group.add_argument("--file", type=str, help="Ruta a un archivo markdown específico.")
    args = parser.parse_args()

    if args.file:
        p = Path(args.file).expanduser()
        if not p.is_file():
            print(f"Error: archivo no encontrado: {p}")
            sys.exit(1)
        print(p.read_text(encoding="utf-8"))
        return

    files = _gather_markdown_files()
    if not files:
        print("No se encontraron archivos markdown en la wiki.")
        return

    results = _simple_search(args.query, files)
    if not results:
        print(f"No se encontraron coincidencias para: {args.query}")
        return

    print(f"Se encontraron {len(results)} página(s) con coincidencias:\n")
    for filepath, count in results[:20]:
        rel = filepath.relative_to(WIKI_PATH)
        print(f"- {rel} ({count} coincidencia{'s' if count != 1 else ''})")
        try:
            text = filepath.read_text(encoding="utf-8")
        except Exception:
            text = "[no se pudo leer]"
        print(f"  Extracto: {_print_excerpt(text)}\n")


if __name__ == "__main__":
    main()
