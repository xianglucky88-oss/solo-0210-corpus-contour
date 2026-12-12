"""Project external span annotations onto streamed text bytes."""
from .limits import check_limit
from .spans import resolve_spans
from .units import utf8_units


def annotate_text(chunks, ranges, max_bytes=65536):
    units = []
    end = 0
    for unit in utf8_units(chunks):
        end = unit[2]
        check_limit(end, max_bytes, 0)
        units.append(unit)
    return ''.join(char for char, _, _ in units), resolve_spans(units, end, ranges)
