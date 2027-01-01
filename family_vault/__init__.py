"""Family Vault data core.

Phase 1 implements the local JSON index, Markdown dossiers, validation, and
read-only CLI/MCP access. Phase 2 adds the read-only browser UI in ``app/``;
Phase 3 extends that UI with local editing, save safety, backups and ZIP export;
Phase 4 adds gated CLI/MCP write tools and optional local audit.
This package deliberately contains no user data.
"""

__version__ = "0.4.0"
