"""ORM models package.

Version 1.0 establishes the database foundation without procurement tables.
Domain models (departments, vendors, contracts, etc.) will be added in V2+.
"""

from app.database.base import Base

__all__ = ["Base"]
