"""Family Vault data core.

Phase 1 implements the local JSON index, Markdown dossiers, validation, and
read-only CLI/MCP access. Phase 2 adds the read-only browser UI in ``app/``;
Phase 3 extends that UI with local editing, save safety, backups and ZIP export;
Phase 4 adds gated CLI/MCP write tools and optional local audit.
Phase 5 adds Markdown import, safe ZIP/index export/import, and search support.
Phase 6 adds media, research questions and safer reference cleanup.
Phase 7 adds privacy-filtered exports, agent profiles, history helpers and CSV/GEDCOM import.
Phase 8 adds structured export, backup packages and retry-safe import foundations.
Phase 9 adds the private research search ledger, derived coverage and source deduplication fields.
Phase 10 adds source snapshots linked through media, capture metadata and link status on sources.
Phase 11 adds a derived, network-free link and snapshot review API.
Phase 12 adds derived snapshot text extraction and searchable source snapshots.
Phase 13 adds snapshot timelines and word-level text-change review.
Phase 14 adds per-source review intervals and a refresh/review workflow.
This package deliberately contains no user data.
"""

__version__ = "0.14.0"
