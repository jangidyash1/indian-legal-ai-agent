# Source layout

## Stable (tested, used by the web app)

| Module | What it does |
|:--|:--|
| `statutes/transition.py` | Flags old IPC/CrPC/Evidence Act references and maps them to BNS/BNSS/BSA |
| `limitation/engine.py` | Deterministic limitation and deadline calculator |
| `privacy/scanner.py` | Detects personal identifiers and protected-identity matters |
| `chronology/builder.py` | Builds the List of Dates and Events from the facts of a matter |
| `matters/matter_folder.py` | One isolated local folder per matter |
| `filing/` | OCR check, court-style bookmarks and the registry defect checker (needs `pypdf`; OCR needs OCRmyPDF) |
| `cli.py` | Command line for all of the above |
| `mcp_tools.py`, `mcp_server.py` | MCP server exposing the tools above to AI assistants (see `docs/MCP.md`) |
| `verification/citation_parser.py` | Extracts SCC/AIR/INSC citations and checks them against a local index |

Apart from `mcp_server.py`, which needs the `mcp` package, these modules use only the Python standard library and are covered by the tests in `tests/`.

## Experimental (untested scaffolding)

`bookmarking/`, `connectors/`, `ingestion/`, `lists/`, `llm/`, `memory/`, `monitors/`, `prompting/`, `security/` and `skills/`, and the `ocr` and `draft` commands of `cli.py`.

These are early drafts of planned features. They have not been tested end to end and may change or be removed. A module moves to "Stable" once it has tests and is used by a working feature.
