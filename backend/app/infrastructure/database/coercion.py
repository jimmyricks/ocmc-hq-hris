"""
Coerce loose request values (strings from raw dict payloads) to a model's column types.
"""
from datetime import date, datetime
from typing import Any


def coerce_column_values(model: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of *data* with string values converted to each column's Python type."""
    if not data:
        return data

    from sqlalchemy.sql.sqltypes import String, Text, DateTime, Date, Integer, Float, BigInteger, SmallInteger, Numeric, DECIMAL, REAL

    cols = getattr(model, "__table__").columns
    out = dict(data)
    for key, value in list(out.items()):
        if key not in cols:
            continue
        col = cols[key]

        if value in (None, ""):
            if col.nullable:
                out[key] = None
            elif value == "" and isinstance(col.type, (String, Text)):
                out[key] = ""
            continue

        if isinstance(col.type, (Integer, BigInteger, SmallInteger)) and isinstance(value, str):
            try:
                out[key] = int(value)
            except (ValueError, TypeError):
                pass

        elif isinstance(col.type, (Float, Numeric, DECIMAL, REAL)) and isinstance(value, str):
            try:
                out[key] = float(value)
            except (ValueError, TypeError):
                pass

        elif isinstance(col.type, DateTime) and isinstance(value, str):
            v = value.strip()
            if v.endswith("Z"):
                v = v[:-1] + "+00:00"
            try:
                out[key] = datetime.fromisoformat(v)
            except ValueError:
                pass

        elif isinstance(col.type, Date) and isinstance(value, str):
            v = value.strip()
            try:
                out[key] = datetime.fromisoformat(v.replace("Z", "+00:00")).date()
            except ValueError:
                try:
                    out[key] = date.fromisoformat(v)
                except ValueError:
                    pass
    return out
