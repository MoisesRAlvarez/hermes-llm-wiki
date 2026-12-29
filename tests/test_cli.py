import os
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

import pytest

from scripts.wiki_metadata import parse_frontmatter, parse_sources

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def wiki(tmp_path):
    return tmp_path / "wiki"


@pytest.fixture
def run_cli(wiki):
    def run(script, *args, status=0):
        result = subprocess.run(
            [sys.executable, SCRIPTS / f"{script}.py", *args],
            env={**os.environ, "WIKI_PATH": str(wiki)},
            capture_output=True,
            text=True,
            timeout=10,
        )
        assert result.returncode == status, result.stdout + result.stderr
        return result.stdout + result.stderr

    return run


def test_repeated_ingest_preserves_sources_and_tracks_changes(run_cli, wiki):
    for text in ["Primera nota", "\nSegunda nota", "Tercera nota"]:
        run_cli("ingest", "--type", "text", "--text", text)
    page = wiki / "entities/texto-pegado.md"
    fields, _ = parse_frontmatter(page.read_text(encoding="utf-8"))
    sources = [wiki / path for path in parse_sources(fields["sources"])]
    assert len(sources) == 3
    assert set(sources) == set((wiki / "raw/articles").glob("*.md"))
    assert (wiki / "index.md").read_text().count("[[texto-pegado]]") == 1
    run_cli("lint")
    log = (wiki / "log.md").read_text()
    assert log.count("ingest | texto-pegado") == 3
    assert "lint | 0 issues found" in log

    with sources[0].open("a", encoding="utf-8") as file:
        file.write("Cambio")
    assert f"{sources[0].name} sha256 no coincide" in run_cli("lint")


def test_file_ingest_and_search(run_cli, wiki, tmp_path):
    source = tmp_path / "notas.md"
    source.write_text("Índice e índice", encoding="utf-8")
    run_cli("ingest", "--source", source, "--type", "file")
    page = wiki / "entities/notas.md"
    assert run_cli("query", "--file", page).strip() == page.read_text().strip()
    (wiki / "concepts/otro.md").write_text("Índice", encoding="utf-8")
    output = run_cli("query", "-q", "ÍNDICE")
    assert output.index("(2 coincidencias)") < output.index("(1 coincidencia)")
    assert "No se encontraron coincidencias" in run_cli("query", "-q", "ausente")


def test_http_ingest(run_cli, wiki, tmp_path):
    (tmp_path / "nota.md").write_text("Nota remota", encoding="utf-8")
    handler = partial(SimpleHTTPRequestHandler, directory=str(tmp_path))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/nota.md"
            run_cli("ingest", "--type", "url", "--source", url)
        finally:
            server.shutdown()
            thread.join()
    raw, = (wiki / "raw/articles").glob("*.md")
    fields, body = parse_frontmatter(raw.read_text())
    assert fields["source_url"] == url
    assert body == "Nota remota"


def test_lint_reports_page_errors(run_cli, wiki):
    run_cli("ingest", "--type", "text", "--text", "Hola")
    (wiki / "concepts/nota.md").write_text("---\ntitle: Nota\n---\n[[ausente]]")
    report = run_cli("lint")
    assert "[[ausente]] no existe" in report
    assert "nota.md: falta en index.md" in report
    assert "nota.md: sin enlaces entrantes" in report
    assert "falta campo 'created'" in report


def test_exports_match_wiki(run_cli, wiki, tmp_path):
    run_cli("ingest", "--type", "text", "--text", "Notas de café")
    files = {p.relative_to(wiki).as_posix(): p.read_bytes() for p in wiki.rglob("*.md")}
    archive = tmp_path / "salida/wiki.zip"
    run_cli("export", "--format", "zip", "--output", archive)
    with ZipFile(archive) as zf:
        assert {name: zf.read(name) for name in zf.namelist()} == files

    output = wiki / "export.md"
    for _ in range(2):
        run_cli("export", "--format", "markdown", "--output", output)
        text = output.read_text(encoding="utf-8")
        assert "# export.md" not in text
        for name, data in files.items():
            assert f"# {name}\n\n{data.decode()}" in text


def test_empty_wiki_and_invalid_inputs(run_cli, wiki, tmp_path):
    assert "archivo no encontrado" in run_cli(
        "ingest", "--type", "file", "--source", tmp_path / "missing.md", status=1
    )
    assert "Usa --text" in run_cli("ingest", "--type", "file", "--text", "Hola", status=2)
    assert "No se encontraron archivos" in run_cli("query", "-q", "algo")
    assert "No hay archivos" in run_cli(
        "export", "--format", "zip", "--output", tmp_path / "empty.zip", status=1
    )
    run_cli("lint")
    assert "0 issues found" in (wiki / "log.md").read_text()


def test_legacy_http_source_with_crlf(run_cli, wiki):
    import hashlib

    run_cli("ingest", "--type", "text", "--text", "Nota")
    raw, = (wiki / "raw/articles").glob("*.md")
    content = b"primera\r\nsegunda\r\n"
    digest = hashlib.sha256(content).hexdigest()
    header = f"---\nsource_type: url\nsha256: {digest}\n---\n\n"
    raw.write_bytes(header.encode() + content)
    assert "Deriva de fuente" not in run_cli("lint")
    raw.write_bytes(header.encode() + content + b"cambio")
    assert "sha256 no coincide" in run_cli("lint")
