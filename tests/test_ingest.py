import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "scripts"))

import ingest


def test_sha256_of_text():
    assert ingest._sha256_of_text("hola") == "afebd4b6c14b129e0de8d3df5f23df0a4da5dd3bd0ef3a5f757d4e1fbd645a40"


def test_save_raw_and_parse_frontmatter(tmp_path, monkeypatch):
    wiki_dir = tmp_path / "wiki"
    monkeypatch.setenv("WIKI_PATH", str(wiki_dir))
    monkeypatch.setattr(ingest, "WIKI_PATH", wiki_dir)
    for p in ingest.RAW_DIRS.values():
        p.mkdir(parents=True, exist_ok=True)

    content = "Este es un texto de prueba."
    saved = ingest._save_raw("articles", "test-source", content)
    assert saved.exists()
    text = saved.read_text(encoding="utf-8")
    fm, body = ingest._parse_frontmatter(text)
    assert fm["source_type"] == "articles"
    assert "sha256" in fm
    assert "Este es un texto de prueba." in body
