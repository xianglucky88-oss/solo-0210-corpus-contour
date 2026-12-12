"""Blank-line grouping with bounded paragraph storage."""
from .lines import byte_lines
from .limits import check_limit


def blocks(chunks, maximum):
    group = []
    for offset, line in byte_lines(chunks, maximum):
        if not line:
            if group:
                yield tuple(group)
                group.clear()
        else:
            start = group[0][0] if group else offset
            check_limit(offset + len(line) - start, maximum, start)
            group.append((offset, line))
    if group:
        yield tuple(group)
