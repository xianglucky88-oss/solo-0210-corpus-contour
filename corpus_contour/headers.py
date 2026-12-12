"""Non-folding ASCII envelope metadata."""
from .limits import CorpusError


def frame_header(line, offset):
    key, sep, value = line.partition(b':')
    if not sep or not key or not all(x in b'abcdefghijklmnopqrstuvwxyz-' for x in key):
        raise CorpusError('invalid envelope header', offset)
    try:
        return key.decode('ascii'), value.strip().decode('ascii')
    except UnicodeError as exc:
        raise CorpusError('non-ASCII envelope header', offset) from exc
