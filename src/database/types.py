"""Custom SQLAlchemy types for cross-database compatibility."""

from typing import Any, List, Optional

from sqlalchemy import JSON, Text, Integer, TypeDecorator
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY


class StringArray(TypeDecorator):
    """
    Type that stores string arrays as JSON for SQLite compatibility,
    or as native ARRAY for PostgreSQL.

    Usage:
        column = mapped_column(StringArray())
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_ARRAY(Text))
        else:
            return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Optional[List[str]], dialect) -> Any:
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value
        return value

    def process_result_value(self, value: Any, dialect) -> Optional[List[str]]:
        if value is None:
            return None
        if isinstance(value, list):
            return value
        return list(value)


class IntegerArray(TypeDecorator):
    """
    Type that stores integer arrays as JSON for SQLite compatibility,
    or as native ARRAY for PostgreSQL.

    Usage:
        column = mapped_column(IntegerArray())
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_ARRAY(Integer))
        else:
            return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Optional[List[int]], dialect) -> Any:
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value
        return value

    def process_result_value(self, value: Any, dialect) -> Optional[List[int]]:
        if value is None:
            return None
        if isinstance(value, list):
            return [int(v) for v in value]
        return list(value)


class JSONType(TypeDecorator):
    """
    Type that stores JSON - uses JSONB for PostgreSQL, JSON for others.

    Usage:
        column = mapped_column(JSONType())
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Any, dialect) -> Any:
        return value

    def process_result_value(self, value: Any, dialect) -> Any:
        return value
