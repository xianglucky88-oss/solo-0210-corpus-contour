"""Byte-framed lines with CRLF support and original offsets."""
from .limits import check_limit


def byte_lines(chunks, max_bytes=65536):
    pending = bytearray()
    start = 0
    for chunk in chunks:
        cursor = 0
        while cursor < len(chunk):
            newline = chunk.find(b'\n', cursor)
            end = len(chunk) if newline < 0 else newline
            check_limit(len(pending) + end - cursor, max_bytes, start)
            pending.extend(chunk[cursor:end])
            if newline < 0:
                break
            length = len(pending) + 1
            yield start, bytes(pending.removesuffix(b'\r'))
            start += length
            pending.clear()
            cursor = newline + 1
    if pending:
        yield start, bytes(pending)
