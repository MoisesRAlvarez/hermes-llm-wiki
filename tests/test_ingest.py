import hashlib

from scripts import ingest
from scripts.wiki_metadata import parse_frontmatter, parse_sources


def test_sha256_of_text():
    assert ingest._sha256_of_text("hola") == "b221d9dbb083a7f33428d7c2a3c3198ae925614d70210e28716ccaa7cd4ddb79"


def test_save_raw_and_parse_frontmatter(tmp_path, monkeypatch):
    monkeypatch.setitem(ingest.RAW_DIRS, "articles", tmp_path)
    content = "\nEste es un texto de prueba.\n---\n"
    saved = ingest._save_raw("articles", "test-source", content)
    fields, body = parse_frontmatter(saved.read_text(encoding="utf-8"))
    assert saved.parent == tmp_path
    assert fields["source_type"] == "articles"
    assert fields["sha256"] == hashlib.sha256(content.encode()).hexdigest()
    assert body == content


def test_legacy_sources():
    assert parse_sources("""["'raw/a.md'", 'raw/b.md']""") == ["raw/a.md", "raw/b.md"]
    assert parse_sources("[raw/a.md, raw/b.md]") == ["raw/a.md", "raw/b.md"]


def test_four_legacy_ingestions():
    paths = ["raw/a.md", "raw/b.md", "raw/c.md", "raw/d.md"]
    stored = [paths[0]]
    for path in paths[1:]:
        stored = [item.strip() for item in str(stored).strip("[]").split(",")] + [path]
    assert parse_sources(str(stored)) == paths
