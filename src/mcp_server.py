"""
MCP server for the Indian Legal AI Agent.

Exposes the project's tested, deterministic tools over the Model Context Protocol (an open
standard), so any MCP-compatible AI assistant can call them instead of guessing:

- check_criminal_law_references: old IPC/CrPC/Evidence Act references -> BNS/BNSS/BSA
- calculate_limitation / list_limitation_presets: limitation deadlines with every step shown
- scan_for_personal_data: Aadhaar, PAN, phone, email and protected-identity warnings
- build_list_of_dates_and_events: the List of Dates for a petition, from the facts
- check_paperbook / suggest_paperbook_bookmarks / bookmark_paperbook: registry defect check
  (pilot: Delhi High Court, Supreme Court) and court-style bookmarks for a local PDF
- verify_case_citations: checks SCC/AIR/INSC citations against the local verified index

Runs locally over stdio; nothing is sent anywhere by this server.

Usage:
    pip install "mcp>=1.2"
    python -m src.mcp_server
"""

from __future__ import annotations

from typing import List, Optional

from src import mcp_tools

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # MCP Python SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

INSTRUCTIONS = (
    "Deterministic tools for Indian legal practice. Use them instead of answering from memory "
    "when a user asks which new criminal-law provision replaces an IPC/CrPC/Evidence Act section, "
    "when a limitation period or filing deadline must be computed, when a List of Dates is needed, before e-filing a paperbook PDF, before a draft containing "
    "personal data is shared, or to check case citations. Always pass on the tool's warnings and "
    "verification status, and remind the user that a qualified lawyer must check the result."
)

server = _Server("indian-legal-ai-agent", instructions=INSTRUCTIONS)


@server.tool()
def check_criminal_law_references(text: str, offence_date: Optional[str] = None) -> dict:
    """Find IPC, CrPC and Indian Evidence Act section references in a draft and give the
    corresponding BNS, BNSS or BSA provision. If offence_date (YYYY-MM-DD) is given, flags an
    ERROR where the IPC is cited for an offence on or after 1 July 2024."""
    return mcp_tools.check_criminal_law_references(text, offence_date)


@server.tool()
def list_limitation_presets() -> dict:
    """List the built-in limitation periods (Limitation Act articles, Arbitration Act s. 34(3),
    NI Act ss. 138/142, Commercial Courts Act s. 13(1A), SLP) with their statutory source."""
    return mcp_tools.list_limitation_presets()


@server.tool()
def calculate_limitation(
    start_date: str,
    preset_id: Optional[str] = None,
    years: int = 0,
    months: int = 0,
    days: int = 0,
    court_closed_dates: Optional[List[str]] = None,
    excluded_periods: Optional[List[List[str]]] = None,
) -> dict:
    """Compute the last day of a limitation period. start_date is the date from which the
    period is reckoned (YYYY-MM-DD; it is excluded under s. 12(1) Limitation Act). Use a
    preset_id from list_limitation_presets, or give years/months/days. court_closed_dates are
    dates the court is closed (s. 4); excluded_periods are [start, end] pairs of excludable time,
    such as time taken to obtain a certified copy. Returns every step of the calculation."""
    return mcp_tools.calculate_limitation(
        start_date, preset_id, years, months, days, court_closed_dates, excluded_periods
    )


@server.tool()
def scan_for_personal_data(text: str) -> dict:
    """Check a draft for Aadhaar numbers (checksum-validated), PAN, mobile numbers and emails,
    and warn where the law bars identifying a victim of a sexual offence or a child. Matches are
    returned masked."""
    return mcp_tools.scan_for_personal_data(text)


@server.tool()
def build_list_of_dates_and_events(text: str) -> dict:
    """Build the 'List of Dates and Events' for an Indian petition or appeal from the facts of
    a matter. Every date is taken from the text as written (DD.MM.YYYY, 20th May 2023,
    September 12, 2023, 2024-01-10, 'August 2023'), sorted chronologically, with the paragraph
    it came from. Ambiguous day/month order, two-digit years and month-only dates are flagged."""
    return mcp_tools.build_list_of_dates_and_events(text)


@server.tool()
def check_paperbook(pdf_path: str, court: str = "DHC") -> dict:
    """Check a local paperbook PDF for common registry defects before e-filing. court is 'DHC'
    (Delhi High Court) or 'SCI' (Supreme Court of India). Pilot: reports DEFECT / CHECK / OK per
    rule with pages, plus a manual checklist; it cannot see signatures or stamps."""
    return mcp_tools.check_paperbook(pdf_path, court)


@server.tool()
def suggest_paperbook_bookmarks(pdf_path: str) -> dict:
    """Draft court-style bookmarks for a local paperbook PDF from its index and headings:
    page ranges in every title, separate Prayer, provision of law in application titles, no 'Colly'.
    Also lists pages that have no searchable text (need OCR)."""
    return mcp_tools.suggest_paperbook_bookmarks(pdf_path)


@server.tool()
def bookmark_paperbook(pdf_path: str, output_path: str, titles: Optional[str] = None) -> dict:
    """Write bookmarks into a new copy of a local PDF (the original is never changed). titles is
    optional: lines of 'Title | first page'; without it the suggested bookmarks are used."""
    return mcp_tools.bookmark_paperbook(pdf_path, output_path, titles)


@server.tool()
def prepare_sc_filing(draft_text: str, details: Optional[str] = None, output_path: Optional[str] = None) -> dict:
    """Supreme Court filing workspace (pilot). From the draft text, extract matter details and
    draft the Index, Office Report on Limitation, cover page and listing proforma, with
    cross-checks (annexure sequence, List of Dates vs petition, limitation vs condonation
    application, certified copy). details: optional 'key: value' lines overriding the
    extracted ones (see details_spec in the result). output_path: write the set as .docx."""
    return mcp_tools.prepare_sc_filing(draft_text, details, output_path)


@server.tool()
def draft_vakalatnama(details: dict, output_path: Optional[str] = None) -> dict:
    """Draft a vakalatnama (court: SCI with memo of appearance, DHC, or OTHER with court_name).
    details keys: court, court_name, case_no, petitioner, respondent, role, clients (one per
    line), advocates ('Name | Enrolment No.' per line), aor_code, address, contact,
    compromise ('yes' to authorise), money ('yes' to authorise), place, date. Returns the
    text and checks; output_path writes a .docx."""
    return mcp_tools.draft_vakalatnama(details, output_path)


@server.tool()
def make_fee_invoice(details: dict, output_path: Optional[str] = None) -> dict:
    """Professional fee invoice for an advocate: fees ('date | work | amount' lines) and
    expenses ('description | amount' lines) kept apart, advance and TDS set off, amount in
    words (Indian numbering), and the GST note for legal services (reverse charge for
    business clients, exempt otherwise). Other keys: adv_name, adv_address, adv_contact,
    adv_pan, adv_gstin, bank, invoice_no, invoice_date, client_name, client_address,
    client_type ('business' or 'other'), client_gstin, matter, advance, tds, terms."""
    return mcp_tools.make_fee_invoice(details, output_path)


@server.tool()
def verify_case_citations(text: str) -> dict:
    """Extract SCC, AIR and Supreme Court neutral (INSC) citations from text and check each
    against the local verified index. Anything not found is flagged for manual verification."""
    return mcp_tools.verify_case_citations(text)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
