"""Read length-addressed document envelopes from continuous batches."""
from .byte_cursor import ByteCursor
from .headers import frame_header
from .limits import CorpusError, check_limit
from .text_line import text_line


def read_envelopes(chunks, max_bytes=65536):
    reader = ByteCursor(chunks)
    while True:
        start = reader.offset
        line = reader.line(1024)
        if line is None:
            return
        headers = {}
        while line:
            key, value = frame_header(line, start)
            if key in headers or len(headers) >= 16:
                raise CorpusError('duplicate or excessive headers', start)
            headers[key] = value
            line = reader.line(1024)
        size = headers.get('content-length', '')
        if line is None or not size.isdecimal() or not headers.get('document-id'):
            raise CorpusError('incomplete document envelope', start)
        size = int(size)
        payload = reader.offset
        check_limit(size, max_bytes, payload)
        yield headers['document-id'], text_line(reader.exact(size), payload), payload
