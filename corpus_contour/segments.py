"""Record-separator framing for JSON texts containing physical newlines."""
from .limits import CorpusError, check_limit


def segments(chunks, maximum):
    record = bytearray()
    offset = 0
    start = None
    for chunk in chunks:
        for byte in chunk:
            if byte == 30:
                if start is not None:
                    yield start, bytes(record)
                    record.clear()
                start = offset + 1
            elif start is None:
                raise CorpusError('missing record separator', offset)
            else:
                check_limit(len(record) + 1, maximum, start)
                record.append(byte)
            offset += 1
    if start is not None:
        yield start, bytes(record)
