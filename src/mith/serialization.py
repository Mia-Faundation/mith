"""Tagged JSON encoding for exact mathematical data."""
import json
from dataclasses import fields, is_dataclass
from enum import Enum
from fractions import Fraction
from math import isfinite


def _decimal(value):
    # Python limits str(int) for large inputs. Small chunks preserve the full value.
    if value.bit_length() < 1024:
        return str(value)
    sign = "-" if value < 0 else ""
    value = abs(value)
    chunks = []
    while value >= 10**9:
        value, chunk = divmod(value, 10**9)
        chunks.append(f"{chunk:09d}")
    return sign + str(value) + "".join(reversed(chunks))


def encode(value):
    """Encode integers as decimal strings so JavaScript preserves every bit."""
    if isinstance(value, Enum):
        return encode(value.value)
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, Fraction):
        return {"type": "rational", "numerator": _decimal(value.numerator),
                "denominator": _decimal(value.denominator)}
    if isinstance(value, int):
        return {"type": "integer", "value": _decimal(value)}
    if isinstance(value, float):
        if not isfinite(value):
            raise ValueError("Nonfinite JSON number")
        return {"type": "binary64", "hex": value.hex()}
    if isinstance(value, (tuple, list)):
        return [encode(item) for item in value]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        return {key: encode(item) for key, item in value.items()}
    from .array import Array

    if isinstance(value, Array):
        return value.to_dict()
    if is_dataclass(value):
        return {"type": type(value).__name__,
                **{f.name: encode(getattr(value, f.name))
                   for f in fields(value) if not f.name.startswith("_")}}
    from .polynomial import Polynomial

    if isinstance(value, Polynomial):
        return {"type": "Polynomial", "coefficients": encode(value.coefficients)}
    raise TypeError(f"No JSON encoding for {type(value).__name__}")


def to_json(value):
    return json.dumps(encode(value), ensure_ascii=False, sort_keys=True, allow_nan=False)


class Serializable:
    __slots__ = ()

    def to_dict(self):
        return encode(self)

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True, allow_nan=False)
