"""Map a CSV header to training data without silently dropping columns."""
from .limits import CorpusError


def projection(header, required, offset):
    if len(set(header)) != len(header) or not set(required) <= set(header):
        raise CorpusError('invalid or incomplete CSV header', offset)
    return tuple(header.index(name) for name in required)
