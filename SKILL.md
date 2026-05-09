---
name: llm-wiki
description: "Karpathy LLM Wiki: construir/consultar una base de conocimiento markdown interconectada."
version: 2.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [wiki, knowledge-base, research, notes, markdown, rag-alternative]
    category: research
    related_skills: [obsidian, arxiv]
---
# Karpathy LLM Wiki

Construye y mantén una base de conocimiento persistente y acumulativa como archivos markdown interconectados.
A diferencia del RAG tradicional (que redescubre conocimiento en cada consulta), la wiki compila el conocimiento una vez y lo mantiene actualizado. Las referencias cruzadas ya están allí, las contradicciones se señalan y la síntesis refleja todo lo ingerido.

## Cuándo se activa esta habilidad
Usa esta skill cuando el usuario:
- Pida crear, construir o iniciar una wiki o base de conocimiento.
- Pida ingerir, agregar o procesar una fuente en su wiki.
- Haga una pregunta y exista una wiki en la ruta configurada.
- Pida linting, auditoría o chequeo de salud de su wiki.
- Mencione su wiki, base de conocimiento o notas en un contexto de investigación.

## Ubicación de la wiki
Se configura con la variable de entorno `WIKI_PATH` (por ejemplo en `~/.hermes/.env`).
Si no está definida, usa `~/wiki`.

bash
WIKI="${WIKI_PATH:-$HOME/wiki}"

La wiki es solo un directorio de archivos markdown: ábrela en Obsidian, VS Code o cualquier editor. No requiere base de datos ni herramientas especiales.

## Arquitectura – Tres capas

wiki/
├── SCHEMA.md
├── index.md
├── log.md
├── raw/
│   ├── articles/
│   ├── papers/
│   ├── transcripts/
│   └── assets/
├── entities/
├── concepts/
├── comparisons/
└── queries/

- Capa 1 – Fuentes crudas: inmutables. El agente solo lee.
- Capa 2 – La wiki: archivos markdown gestionados por el agente.
- Capa 3 – El esquema: `SCHEMA.md` define estructura, convenciones y taxonomía.

## Operaciones principales
1. Ingesta
2. Consulta
3. Lint

Cada acción actualiza `index.md` y `log.md` para mantener la navegación y la trazabilidad.
