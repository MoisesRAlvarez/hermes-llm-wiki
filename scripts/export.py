#!/usr/bin/env python3
"""
Exporta la LLM Wiki a un único archivo markdown o a un archivo zip.

Uso:
    python scripts/export.py --format markdown --output wiki_export.md
    python scripts/export.py --format zip --output wiki_export.zip
"""

import os
import sys
import zipfile
from pathlib import Path

WIKI_PATH = Path(os.getenv("WIKI_PATH", Path.home() / "wiki")).expanduser().resolve()


def _gather_files() -> list[Path]:
    return [p for p in WIKI_PATH.rglob("*.md") if p.is_file()]


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Exporta la LLM Wiki.")
    parser.add_argument(
        "--format",
        choices=["markdown", "zip"],
        required=True,
        help="Formato de exportación.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Ruta del archivo de salida.",
    )
    args = parser.parse_args()

    out = Path(args.output).expanduser()
    files = [p for p in _gather_files() if p.resolve() != out.resolve()]
    if not files:
        print("No hay archivos markdown para exportar.")
        sys.exit(1)

    out.parent.mkdir(parents=True, exist_ok=True)

    if args.format == "markdown":
        with out.open("w", encoding="utf-8") as fout:
            for f in sorted(files):
                rel = f.relative_to(WIKI_PATH)
                fout.write(f"\n\n# {rel}\n\n")
                try:
                    fout.write(f.read_text(encoding="utf-8"))
                except Exception:
                    fout.write("[error leyendo archivo]\n")
        print(f"Exportadas {len(files)} páginas a {out}")
    else:
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                arcname = f.relative_to(WIKI_PATH)
                zf.write(f, arcname)
        print(f"Exportados {len(files)} archivos a {out}")


if __name__ == "__main__":
    main()
