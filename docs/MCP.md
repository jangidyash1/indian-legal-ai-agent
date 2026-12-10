# Using the tools inside an AI assistant (MCP)

This project includes an MCP server. MCP (Model Context Protocol) is an open standard that lets an AI assistant call outside tools. With the server connected, an assistant such as Claude Desktop can run this project's tested code instead of answering from memory. For example, you can ask:

- "Check this FIR for old IPC sections. The offence was on 15 August 2024." *(then paste the text)*
- "An arbitral award was received on 10 January 2026. When is the last day to challenge it under section 34? The court is closed on 10 April."
- "Before I send this draft, does it contain any personal data?"
- "Prepare the List of Dates for this writ petition." *(then paste the facts)*

The server runs on your own computer. It does not send your text anywhere; the assistant you connect it to follows its own privacy terms.

## Tools provided

| Tool | What it does |
|:--|:--|
| `check_criminal_law_references` | Finds IPC / CrPC / Evidence Act references and gives the BNS / BNSS / BSA equivalent; flags an error where the IPC is cited for an offence on or after 1 July 2024 |
| `list_limitation_presets` | Lists the built-in limitation periods with their statutory source |
| `calculate_limitation` | Computes the last day of a limitation period and shows every step (s. 12 exclusion, excluded time, s. 4 court closure) |
| `scan_for_personal_data` | Flags Aadhaar, PAN, phone numbers, emails and protected-identity matters (masked) |
| `build_list_of_dates_and_events` | Builds the List of Dates and Events for a petition from the facts, with paragraph sources and flags for uncertain dates |
| `check_paperbook` | Checks a paperbook PDF on your computer for common registry defects (pilot: Delhi High Court, Supreme Court) |
| `suggest_paperbook_bookmarks` / `bookmark_paperbook` | Drafts court-style bookmarks for a PDF and writes them into a new copy |
| `draft_vakalatnama` / `make_fee_invoice` | Vakalatnama (SC with memo of appearance, Delhi HC, any court) and professional fee invoice (GST note, TDS, amount in words), optionally as .docx |
| `prepare_sc_filing` | Supreme Court filing workspace: matter details, limitation, cross-checks, and the Office Report, Proforma, cover page and Index (optionally as .docx) |
| `verify_case_citations` | Checks SCC / AIR / INSC citations against the local verified index |

Every result carries the verification status of the data it used. Entries marked `pending_lawyer_review` have not yet been checked against the official text.

## Setup

1. Install Python 3.10 or later.
2. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or `git clone` it.
3. Install the MCP library:

   ```bash
   pip install "mcp>=1.2" pypdf python-docx
   ```

4. Check that the server starts (press Ctrl+C to stop it):

   ```bash
   cd indian-legal-ai-agent
   python -m src.mcp_server
   ```

5. Add the server to your assistant's MCP configuration. For Claude Desktop, open **Settings → Developer → Edit Config** and add the following, replacing the path with where you saved the repository:

   ```json
   {
     "mcpServers": {
       "indian-legal-ai-agent": {
         "command": "python",
         "args": ["-m", "src.mcp_server"],
         "env": { "PYTHONPATH": "/full/path/to/indian-legal-ai-agent" }
       }
     }
   }
   ```

   On Windows, write the path with double backslashes, for example `"C:\\Users\\you\\indian-legal-ai-agent"`, and use `"py"` instead of `"python"` if that is how Python is started on your machine.

6. Restart the assistant. The twelve tools should appear in its list of connected tools.

Any other MCP-compatible client can use the same command (`python -m src.mcp_server`, with the repository on `PYTHONPATH`).

## Limits

These tools are aids for qualified lawyers, not legal advice. The assistant should pass on each tool's warnings and verification status; check every result against the primary source before relying on it.
