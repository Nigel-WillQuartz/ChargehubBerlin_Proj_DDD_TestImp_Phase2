"""Shared Kernel: Authentication & Authorization.

This context is intentionally small:
- It owns user identities, roles, and approval status.
- It exposes application use cases used by the Streamlit UI.

It is "shared" because every bounded context (station search, rating, etc.)
can depend on it without creating coupling between those contexts.
"""
