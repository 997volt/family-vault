#!/usr/bin/env python3
"""Standalone read-only MCP entry point for Family Vault Phase 1."""
from __future__ import annotations

from family_vault.mcp import main

if __name__ == "__main__":
    raise SystemExit(main())
