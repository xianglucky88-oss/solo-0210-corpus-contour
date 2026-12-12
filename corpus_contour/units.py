"""Lossless UTF-8 code points with source byte coordinates."""
from .limits import CorpusError


def utf8_units(chunks):
    pending = bytearray()
    start = width = offset = 0
    for chunk in chunks:
        for byte in chunk:
            if not pending:
                start = offset
                if byte < 0x80:
                    width = 1
                elif 0xC2 <= byte <= 0xDF:
                    width = 2
                elif 0xE0 <= byte <= 0xEF:
                    width = 3
                elif 0xF0 <= byte <= 0xF4:
                    width = 4
                else:
                    raise CorpusError('invalid UTF-8 lead byte', offset)
            elif not 0x80 <= byte <= 0xBF:
                raise CorpusError('invalid UTF-8 continuation', offset)
            pending.append(byte)
            offset += 1
            if len(pending) == width:
                try:
                    char = pending.decode('utf-8')
                except UnicodeDecodeError as exc:
                    raise CorpusError('invalid UTF-8 scalar', start) from exc
                yield char, start, offset
                pending.clear()
    if pending:
        raise CorpusError('truncated UTF-8', start)
