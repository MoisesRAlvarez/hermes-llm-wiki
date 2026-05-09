#!/usr/bin/env python3
"""
Ingesta una fuente (URL, archivo o texto) en la LLM Wiki.

Uso:
    python scripts/ingest.py --source "<URL o ruta de archivo>" --type url
    python scripts/ingest.py --text "Texto markdown" --type text
"""

import hashlib
import datetime
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

WIKI_PATH = Path(os.getenv("WIKI_PATH", Path.home() / "wiki")).expanduser().resolve()
RAW_DIRS = {
    "articles": WIKI_PATH / "raw" / "articles",
    "papers": WIKI_PATH / "raw" / "papers",
    "transcripts": WIKI_PATH / "raw" / "transcripts",
    "assets": WIKI_PATH / "raw" / "assets",
}
ENTITIES_DIR = WIKI_PATH / "entities"
CONCEPTS_DIR = WIKI_PATH / "concepts"
COMPARISONS_DIR = WIKI_PATH / "comparisons"
QUERIES_DIR = WIKI_PATH / "queries"
INDEX_FILE = WIKI_PATH / "index.md"
LOG_FILE = WIKI_PATH / "log.md"
SCHEMA_FILE = WIKI_PATH / "SCHEMA.md"

for d in RAW_DIRS.values():
    d.mkdir(parents=True, exist_ok=True)
for d in [ENTITIES_DIR, CONCEPTS_DIR, COMPARISONS_DIR, QUERIES_DIR]:
    d.mkdir(parents=True, exist_ok=True)
WIKI_PATH.mkdir(parents=True, exist_ok=True)


def _make_safe_filename(text: str) -> str:
    slug = re.sub(r"[^0-9a-zA-Z-_.]+", "-", text.strip())
    slug = re.sub(r"-+", "-", slug).strip("-_.")
    return slug.lower()[:200] or "item"


def _sha256_of_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_frontmatter(content: str):
    if not content.startswith("---"):
        return None, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content
    fm_raw = parts[1].strip()
    body = parts[2].lstrip("\n")
    fm = {}
    for line in fm_raw.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fm[key.strip()] = value.strip()
    return fm, body


def _fetch_url_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        content_type = response.headers.get("Content-Type", "")
        data = response.read()
        if b"application/pdf" in content_type.encode("utf-8"):
            raise ValueError("PDF ingest no está soportado directamente en este script.")
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return data.decode("latin-1", errors="replace")


def _save_raw(source_type: str, identifier: str, content: str) -> Path:
    today = datetime.date.today().isoformat()
    safe = _make_safe_filename(identifier)
    timestamp = datetime.datetime.now().strftime("%H%M%S")
    filename = f"{today}_{safe}_{timestamp}.md"
    out_path = RAW_DIRS.get(source_type, RAW_DIRS["articles"]) / filename
    front = (
        "---\n"
        f"source_type: {source_type}\n"
        f"source_url: {identifier if source_type in ('url', 'text') else ''}\n"
        f"ingested: {today}\n"
        f"sha256: {_sha256_of_text(content)}\n"
        "---\n\n"
    )
    out_path.write_text(front + content, encoding="utf-8")
    return out_path


def _create_or_update_page(page_type: str, title: str, content: str, sources: list[Path]) -> Path:
    folder_map = {
        "entity": ENTITIES_DIR,
        "concept": CONCEPTS_DIR,
        "comparison": COMPARISONS_DIR,
        "query": QUERIES_DIR,
    }
    folder = folder_map[page_type]
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{_make_safe_filename(title)}.md"
    out_path = folder / filename
    created = datetime.date.today().isoformat()
    updated = created
    sources_rel = [str(p.relative_to(WIKI_PATH).as_posix()) for p in sources]
    if out_path.exists():
        existing = out_path.read_text(encoding="utf-8")
        fm, body = _parse_frontmatter(existing)
        if fm:
            created = fm.get("created", created)
            updated = datetime.date.today().isoformat()
            existing_sources = fm.get("sources", "")
            if isinstance(existing_sources, str):
                existing_sources = [s.strip() for s in existing_sources.strip("[]").split(",") if s.strip()]
            sources_rel = sorted(set(existing_sources + sources_rel))
    frontmatter = (
        "---\n"
        f"title: {title}\n"
        f"created: {created}\n"
        f"updated: {updated}\n"
        f"type: {page_type}\n"
        f"tags: [ingestado]\n"
        f"sources: {sources_rel}\n"
        f"confidence: medium\n"
        "---\n\n"
    )
    if not content.strip().startswith("#"):
        content = f"# {title}\n\n{content.strip()}"
    out_path.write_text(frontmatter + content.strip() + "\n", encoding="utf-8")
    return out_path


def _render_index():
    sections = {
        "Conceptos": sorted(CONCEPTS_DIR.glob("*.md")),
        "Entidades": sorted(ENTITIES_DIR.glob("*.md")),
        "Comparaciones": sorted(COMPARISONS_DIR.glob("*.md")),
        "Consultas": sorted(QUERIES_DIR.glob("*.md")),
    }
    total = sum(len(files) for files in sections.values())
    now = datetime.date.today().isoformat()
    lines = [
        "Wiki Index",
        "",
        "Catálogo de contenido. Cada página de la wiki está listada bajo su tipo con un resumen breve.",
        f"Última actualización: {now} | Páginas totales: {total}",
        "",
    ]
    for title, files in sections.items():
        lines.append(title)
        lines.append("")
        if not files:
            lines.append("(vacío)")
            lines.append("")
            continue
        for f in files:
            fm, body = _parse_frontmatter(f.read_text(encoding="utf-8"))
            page_title = fm.get("title", f.stem) if fm else f.stem
            summary = "".join(body.strip().splitlines()[:2]).strip()
            if len(summary) > 140:
                summary = summary[:137].rstrip() + "..."
            lines.append(f"- [[{f.stem}]]: {page_title} — {summary}")
        lines.append("")
    INDEX_FILE.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _log_ingestion(source: str, created_files: list[Path]):
    timestamp = datetime.datetime.now().isoformat()
    entry = f"## [{timestamp}] ingest | {source}\n"
    for p in created_files:
        entry += f"- {p.relative_to(WIKI_PATH).as_posix()}\n"
    entry += "\n"
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(entry)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Ingesta una fuente en la LLM Wiki.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--source", type=str, help="URL o ruta de archivo a ingerir.")
    group.add_argument("--text", type=str, help="Texto markdown puro a ingerir.")
    parser.add_argument("--type", choices=["url", "file", "text"], required=True, help="Tipo de la fuente.")
    args = parser.parse_args()

    if args.text:
        raw_content = args.text
        identifier = "texto-pegado"
        source_type = "text"
    else:
        src = args.source
        if args.type == "url":
            parsed = urlparse(src)
            if not parsed.scheme:
                print("Error: URL no válida.")
                sys.exit(1)
            try:
                raw_content = _fetch_url_text(src)
            except Exception as e:
                print(f"Error al obtener la URL: {e}")
                sys.exit(1)
            source_type = "url"
            identifier = src
        elif args.type == "file":
            p = Path(src).expanduser()
            if not p.is_file():
                print(f"Error: archivo no encontrado: {p}")
                sys.exit(1)
            raw_content = p.read_text(encoding="utf-8")
            source_type = "file"
            identifier = p.stem
        else:
            print("Error: --type debe ser url, file o text.")
            sys.exit(1)

    raw_path = _save_raw(source_type, identifier, raw_content)
    extracted = f"Resumen inicial de {raw_path.name}. Revisa y edita según el contenido real."
    created_page = _create_or_update_page(
        page_type="entity",
        title=identifier.replace("-", " ").title(),
        content=extracted,
        sources=[raw_path],
    )
    _render_index()
    _log_ingestion(identifier, [raw_path, created_page])

    print(f"Ingestado: {source_type} ({identifier})")
    print(f"Fuente cruda guardada en: {raw_path}")
    print(f"Página wiki creada/actualizada: {created_page.relative_to(WIKI_PATH)}")


if __name__ == "__main__":
    main()
