"""Decode record-local UTF-8 with absolute error coordinates."""
from .limits import CorpusError


def text_line(line, start):
    try:
        return line.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise CorpusError('invalid UTF-8', start + exc.start) from exc
