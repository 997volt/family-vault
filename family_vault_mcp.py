#!/usr/bin/env python3
"""Standalone MCP entry point for Family Vault (read-only unless --allow-write)."""
from __future__ import annotations

from family_vault.mcp import main

if __name__ == "__main__":
    raise SystemExit(main())
