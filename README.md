# hermes-llm-wiki

Herramientas de línea de comandos para mantener una wiki local en Markdown. Puedes guardar fuentes, buscar texto, revisar enlaces y metadatos, y exportar la colección completa. Los archivos se pueden editar con cualquier editor de texto.

Los scripts funcionan con la biblioteca estándar de Python. La guía [SKILL.md](SKILL.md) describe cómo trabajar con Hermes. La ingesta por sí sola crea una plantilla de entidad que debes completar manualmente. La búsqueda es literal y los scripts no llaman a un modelo de lenguaje.

## Instalación

Necesitas Git y Python 3.9 o posterior con el módulo `venv`. Los comandos usan Bash en Linux o macOS. Ejecuta los bloques en orden desde la misma terminal.

```bash
git clone https://github.com/MoisesRAlvarez/hermes-llm-wiki.git
cd hermes-llm-wiki
python3 -m venv .venv
source .venv/bin/activate
python --version
```

## Uso

### Crear una wiki de prueba

Por defecto, los cuatro scripts usan `~/wiki`. Para probarlos en un directorio temporal independiente, define `WIKI_PATH` antes de la primera ingesta. Para conservar una wiki a largo plazo, asigna a esa variable una ruta permanente.

```bash
DEMO=$(mktemp -d)
export WIKI_PATH="$DEMO/wiki"
python scripts/ingest.py --type text --text "La fotosíntesis transforma la energía luminosa."
printf '%s\n' 'El cloroplasto contiene clorofila.' > "$DEMO/biologia.md"
python scripts/ingest.py --type file --source "$DEMO/biologia.md"
```

Cada ingesta guarda el texto con su SHA-256 en `raw/articles/`, crea o actualiza una página en `entities/`, regenera `index.md` y registra la operación en `log.md`. Los archivos locales deben estar en UTF-8. Para una URL, combina `--type url` con `--source` y la dirección. El script guarda la respuesta como texto, conserva las etiquetas HTML y rechaza respuestas de tipo `application/pdf`.

**Al repetir una ingesta**, si el nombre de página coincide, se reemplazan el cuerpo y los metadatos de la página salvo la fecha de creación y las referencias acumuladas. Todas las entradas con `--text` comparten `entities/texto-pegado.md`. Guarda las notas que quieras editar por separado en `concepts/` o usa archivos con nombres distintos.

### Buscar y leer

```bash
python scripts/query.py --query "FOTOSÍNTESIS"
python scripts/query.py --file "$WIKI_PATH/entities/biologia.md"
```

La primera consulta encuentra una coincidencia en la fuente de texto de `raw/articles/`. La búsqueda recorre todos los archivos `.md`, incluidos el índice y el registro, ignora mayúsculas y minúsculas y muestra hasta 20 resultados ordenados por número de coincidencias. La segunda consulta imprime la página completa.

### Revisar la wiki

```bash
python scripts/lint.py
tail -n 2 "$WIKI_PATH/log.md"
```

En la wiki del ejemplo, el registro termina con `lint | 0 issues found`. La revisión informa de enlaces `[[nombre]]` rotos, páginas sin enlaces entrantes, ausencias en el índice existente, problemas de metadatos y cambios en las fuentes. Los avisos se muestran en la terminal y el total se guarda en el registro. Los hallazgos por sí solos no provocan un código de salida de error.

Las páginas usan una cabecera delimitada por líneas `---` con los campos `title`, `created`, `updated`, `type`, `tags` y `sources`. El lector admite campos simples de una línea y listas en línea para las fuentes.

### Exportar

```bash
python scripts/export.py --format markdown --output "$DEMO/wiki.md"
python scripts/export.py --format zip --output "$DEMO/wiki.zip"
python -m zipfile -t "$DEMO/wiki.zip"
```

La wiki del ejemplo contiene seis archivos Markdown. La exportación incluye las fuentes, las dos páginas, el índice y el registro. El documento único identifica cada archivo con un encabezado y el ZIP conserva las rutas relativas. Guarda las exportaciones fuera de `WIKI_PATH` para evitar que aparezcan en futuras búsquedas.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| [scripts/](scripts/) | Comandos de ingesta, consulta, revisión y exportación, y lector de metadatos compartido. |
| [tests/](tests/) | Pruebas unitarias y de integración de los comandos. |
| [pytest.ini](pytest.ini) | Configuración de las importaciones para las pruebas. |
| [SKILL.md](SKILL.md) | Instrucciones para el agente Hermes. |
| [CHANGELOG.md](CHANGELOG.md) | Historial de versiones. |
| [LICENSE](LICENSE) | Licencia MIT. |

La primera ingesta crea también `concepts/`, `comparisons/` y `queries/` para las páginas que añadas manualmente. Al regenerar el índice se incluyen las páginas Markdown situadas directamente en esas carpetas y en `entities/`.

## Pruebas

Instala pytest en el entorno virtual activo. Las pruebas usan directorios temporales y un servidor HTTP local para el caso de ingesta por URL.

```bash
python -m pip install -q 'pytest>=8,<9'
python -m pytest -q
```
