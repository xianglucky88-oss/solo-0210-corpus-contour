"""Resolve character ranges to absolute UTF-8 source coordinates."""
from .limits import CorpusError


def resolve_spans(units, end_offset, ranges):
    indexes = [start for _, start, _ in units] + [end_offset]
    result = []
    for begin, end, label in ranges:
        if not isinstance(begin, int) or not isinstance(end, int) or not 0 <= begin <= end < len(indexes):
            raise CorpusError('character span outside document', end_offset)
        result.append((indexes[begin], indexes[end], label))
    return tuple(result)
