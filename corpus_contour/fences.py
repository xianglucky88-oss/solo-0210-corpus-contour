"""Recognize line-aligned code fences and preserve body lines."""
from .limits import CorpusError, check_limit
from .lines import byte_lines


def fenced_blocks(chunks, maximum):
    start = None
    size = 0
    body = []
    for offset, line in byte_lines(chunks, maximum):
        if start is None:
            if line.startswith(b'```') and len(line) > 3 and b'`' not in line[3:]:
                start, language = offset, line[3:].strip()
        elif line.rstrip() == b'```':
            yield start, language, tuple(body)
            body.clear()
            size = 0
            start = None
        else:
            size += len(line) + 1
            check_limit(size, maximum, start)
            body.append((offset, line))
    if start is not None:
        raise CorpusError('unterminated fenced block', start)
