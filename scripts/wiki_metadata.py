"""Metadatos sencillos de las páginas y fuentes de la wiki."""

import ast
import re


def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        return None, text
    end = re.search(r"^---(?:\n|$)", text[4:], re.MULTILINE)
    if not end:
        return None, text

    fields = {}
    for line in text[4:4 + end.start()].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            fields[key.strip()] = value.strip()

    # La ingesta añade una línea vacía antes del contenido original.
    return fields, text[4 + end.end():].removeprefix("\n")


def parse_sources(value: str) -> list[str]:
    # Las versiones anteriores escribían listas de Python, a veces con comillas anidadas.
    try:
        paths = ast.literal_eval(value)
    except (SyntaxError, ValueError):
        paths = None
    if not isinstance(paths, list):
        paths = value.strip("[]").split(",")
    return [path.strip(" \\'\"") for path in paths if isinstance(path, str) and path.strip()]
