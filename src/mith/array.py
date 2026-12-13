"""Compact, read-only binary64 arrays with explicit approximate arithmetic."""
import math
from array import array
from dataclasses import dataclass, field
from math import fsum, isfinite, prod


def _fallback_sumprod(left, right):
    return fsum(a*b for a, b in zip(left, right))


_sumprod = getattr(math, "sumprod", _fallback_sumprod)


def _shape(shape, size):
    shape = tuple(shape)
    if not shape or any(type(n) is not int or n < 0 for n in shape) or prod(shape) != size:
        raise ValueError("Array shape must contain nonnegative dimensions matching its size")
    return shape


@dataclass(frozen=True, init=False)
class Array:
    shape: tuple[int, ...]
    _buffer: bytes = field(repr=False)

    def __init__(self, values, *, shape=None):
        """Explicitly convert flat input to finite binary64 values."""
        data = array("d", values)
        if data.itemsize != 8:
            raise NotImplementedError("The platform does not expose an 8-byte double buffer")
        if not all(map(isfinite, data)):
            raise ValueError("Expected finite binary64 values")
        dims = (len(data),) if shape is None else _shape(shape, len(data))
        object.__setattr__(self, "shape", dims)
        object.__setattr__(self, "_buffer", data.tobytes())

    @property
    def dtype(self):
        return "float64"

    @property
    def size(self):
        return self.nbytes//8

    @property
    def nbytes(self):
        """Size of the backing buffer, excluding Python object overhead."""
        return len(self._buffer)

    @property
    def view(self):
        """A read-only, flat memoryview of the native-endian buffer."""
        return memoryview(self._buffer).cast("d")

    def reshape(self, *shape):
        """Change row-major dimensions while sharing the same backing bytes."""
        result = object.__new__(Array)
        object.__setattr__(result, "shape", _shape(shape, self.size))
        object.__setattr__(result, "_buffer", self._buffer)
        return result

    def __getitem__(self, key):
        indices = key if isinstance(key, tuple) else (key,)
        if len(indices) != len(self.shape):
            raise IndexError("Provide one index per array axis")
        offset = 0
        for index, length in zip(indices, self.shape):
            if type(index) is not int or not -length <= index < length:
                raise IndexError("Array index out of range")
            offset = offset*length+index % length
        return self.view[offset]

    def dot(self, other):
        """Sum rounded binary64 products with an accurate floating-point sum."""
        if len(self.shape) != 1 or self.shape != other.shape:
            raise ValueError("Dot product requires two vectors of equal length")
        result = _sumprod(self.view, other.view)
        if not isfinite(result):
            raise OverflowError("Dot product exceeds finite binary64 range")
        return result

    def __matmul__(self, other):
        if not isinstance(other, Array):
            return NotImplemented
        if len(self.shape) != 2 or len(other.shape) not in (1, 2) or self.shape[1] != other.shape[0]:
            raise ValueError("Expected a matrix and a compatible vector or matrix")
        height, width = self.shape
        cols = other.shape[1] if len(other.shape) == 2 else 1
        data, right = self.view, other.view
        transposed = tuple(right[j::cols] for j in range(cols))
        result_shape = (height, cols) if len(other.shape) == 2 else (height,)
        return Array((_sumprod(data[i*width:(i+1)*width], column)
                      for i in range(height) for column in transposed), shape=result_shape)

    def to_dict(self):
        from .serialization import encode

        return {"type": "Array", "dtype": self.dtype, "shape": encode(self.shape),
                "accuracy": "uncertified_binary64", "values": encode(tuple(self.view))}

    def to_json(self):
        from .serialization import to_json

        return to_json(self)
