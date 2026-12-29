#!/usr/bin/env python3
"""
Lint para la LLM Wiki.

Uso:
    python scripts/lint.py
"""

import hashlib
import os
import re
import datetime
from pathlib import Path

if __package__:
    from .wiki_metadata import parse_frontmatter, parse_sources
else:
    from wiki_metadata import parse_frontmatter, parse_sources

WIKI_PATH = Path(os.getenv("WIKI_PATH", Path.home() / "wiki")).expanduser().resolve()
LOG_FILE = WIKI_PATH / "log.md"


def _collect_md_files() -> list[Path]:
    return [p for p in WIKI_PATH.rglob("*.md") if p.is_file()]


def main():
    issues = {
        "broken_links": [],
        "orphan_pages": [],
        "index_missing": [],
        "frontmatter_errors": [],
        "confidence_low": [],
        "source_drift": [],
        "oversized_pages": [],
        "tag_audit": [],
    }

    all_files = _collect_md_files()
    index_file = WIKI_PATH / "index.md"
    auxiliary = {index_file, LOG_FILE, WIKI_PATH / "SCHEMA.md"}
    pages = [p for p in all_files if p not in auxiliary and WIKI_PATH / "raw" not in p.parents]
    existing_names = {p.stem for p in all_files}
    link_re = re.compile(r"\[\[([^\]]+)\]\]")

    for p in pages:
        try:
            text = p.read_text(encoding="utf-8")
        except Exception as e:
            issues["frontmatter_errors"].append(f"{p.relative_to(WIKI_PATH)}: no se puede leer ({e})")
            continue

        fm, body = parse_frontmatter(text)
        if fm is None:
            issues["frontmatter_errors"].append(f"{p.relative_to(WIKI_PATH)}: frontmatter ausente o malformado")
            continue

        required = ["title", "created", "updated", "type", "tags", "sources"]
        for req in required:
            if req not in fm:
                issues["frontmatter_errors"].append(f"{p.relative_to(WIKI_PATH)}: falta campo '{req}'")

        for tag in fm.get("tags", "").split(","):
            tag = tag.strip()
            if tag and " " in tag:
                issues["tag_audit"].append(f"{p.relative_to(WIKI_PATH)}: etiqueta '{tag}' contiene espacios")

        if fm.get("confidence", "").lower() == "low":
            issues["confidence_low"].append(f"{p.relative_to(WIKI_PATH)}: confidence establecido en low")

        for src in parse_sources(fm.get("sources", "[]")):
            try:
                raw = (WIKI_PATH / src).read_bytes().decode("utf-8")
            except (OSError, UnicodeError):
                issues["source_drift"].append(f"{p.relative_to(WIKI_PATH)}: fuente {src} inaccesible")
                continue
            # Solo deshacer la conversión de saltos del escritor de Windows.
            # Una cabecera LF puede preceder a una respuesta HTTP con CRLF.
            if raw.startswith("---\r\n"):
                raw = raw.replace("\r\n", "\n")
            source_fields, content = parse_frontmatter(raw)
            expected = (source_fields or {}).get("sha256")
            if expected and expected != hashlib.sha256(content.encode("utf-8")).hexdigest():
                issues["source_drift"].append(f"{p.relative_to(WIKI_PATH)}: fuente {src} sha256 no coincide")

        lines = body.splitlines()
        if len(lines) > 200:
            issues["oversized_pages"].append(f"{p.relative_to(WIKI_PATH)}: {len(lines)} líneas")

        for m in link_re.findall(body):
            target = m.strip()
            if target not in existing_names:
                issues["broken_links"].append(f"{p.relative_to(WIKI_PATH)}: [[{target}]] no existe")

    inbound_counts = {p.stem: 0 for p in pages}
    for p in [*pages, index_file]:
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for m in link_re.findall(text):
            name = m.strip()
            if name in inbound_counts:
                inbound_counts[name] += 1
    for name, cnt in inbound_counts.items():
        if cnt == 0:
            issues["orphan_pages"].append(f"{name}.md: sin enlaces entrantes")

    if index_file.is_file():
        index_text = index_file.read_text(encoding="utf-8")
        index_links = set(re.findall(r"\[\[([^\]]+)\]\]", index_text))
        for p in pages:
            if p.parent.name in ("entities", "concepts", "comparisons", "queries"):
                if p.stem not in index_links:
                    issues["index_missing"].append(f"{p.relative_to(WIKI_PATH)}: falta en index.md")

    def _print_section(title, items):
        if items:
            print(f"\n{title} ({len(items)}):")
            for it in items:
                print(f"  - {it}")

    _print_section("Wikilinks rotos", issues["broken_links"])
    _print_section("Páginas huérfanas", issues["orphan_pages"])
    _print_section("Falta en index", issues["index_missing"])
    _print_section("Errores de frontmatter", issues["frontmatter_errors"])
    _print_section("Confianza baja", issues["confidence_low"])
    _print_section("Deriva de fuente", issues["source_drift"])
    _print_section("Páginas sobredimensionadas (>200 líneas)", issues["oversized_pages"])
    _print_section("Auditoría de etiquetas (espacios)", issues["tag_audit"])

    total = sum(len(v) for v in issues.values())
    timestamp = datetime.datetime.now().isoformat()
    entry = f"## [{timestamp}] lint | {total} issues found\n\n"
    WIKI_PATH.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(entry)

    print(f"\nLint completo. Registrado en {LOG_FILE}")


if __name__ == "__main__":
    main()
