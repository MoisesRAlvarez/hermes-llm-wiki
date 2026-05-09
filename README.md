# hermes-llm-wiki 📚

> **Mi base de conocimiento no es solo texto, es un activo vivo y estructurado.**

Como apasionado de la arquitectura de información y la IA, uso este sistema de Wiki personal para que cada aprendizaje técnico quede documentado de forma que tanto humanos como agentes de IA puedan consultarlo. Inspirado en el concepto de "Second Brain".

## 🛠️ Qué hace especial a esta Wiki
- **Markdown con esteroides:** cada nota usa frontmatter YAML para fechas, etiquetas y fuentes.
- **Conexiones semánticas:** los [[wikilinks]] permiten navegar entre conceptos relacionados.
- **Trazabilidad:** se registra un log de acciones para saber cuándo y cómo se ingresó cada conocimiento.
- **AI-Ready:** estructura optimizada para ser indexada por agentes como Hermes.

## 🚀 Flujo de trabajo
Este repositorio no es estático. Se alimenta de los aprendizajes detectados por procesos de ingestión, convirtiendo experiencias en artículos técnicos organizados.

## 📁 Estructura del proyecto
- `SKILL.md` — definición de la skill de Hermes.
- `scripts/` — scripts de ingestión, consulta, lint y exportación.
- `tests/` — pruebas básicas para validar la ingesta.
- `README.md` — documentación del repositorio.
- `CHANGELOG.md` — historial de versiones.
- `LICENSE` — licencia MIT.
- `.gitignore` — archivos y carpetas que no deben incluirse en el repositorio.

## 📌 Uso básico
1. Clona o copia este repositorio a tu máquina.
2. Define `WIKI_PATH` si quieres usar una ruta personalizada.
3. Ingiere una fuente:
   ```bash
   python scripts/ingest.py --source "https://example.com/articulo.md" --type url
   ```
4. Consulta la wiki:
   ```bash
   python scripts/query.py --query "transformer"
   ```
5. Revisa la salud:
   ```bash
   python scripts/lint.py
   ```
6. Exporta a un solo archivo o zip:
   ```bash
   python scripts/export.py --format markdown --output wiki_export.md
   ```
## 📥 Instalación

Para clonar esta base de conocimiento y sus scripts de gestión:

```bash
git clone [https://github.com/MoisesRAlvarez/hermes-llm-wiki.git](https://github.com/MoisesRAlvarez/hermes-llm-wiki.git)
cd hermes-llm-wiki

## 📈 Valor profesional
Este proyecto demuestra disciplina en documentación técnica, dominio de productividad avanzada y capacidad para construir flujos de trabajo automatizados que mantienen el conocimiento actualizado.

---
Documentado por [Moises Rainiel Álvarez Mago](https://github.com/MoisesRAlvarez)
