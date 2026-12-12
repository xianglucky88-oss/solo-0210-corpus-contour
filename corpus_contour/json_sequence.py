"""Read RS-framed records that each have a terminating LF."""
from .json_value import json_value
from .limits import CorpusError
from .records import text_record
from .segments import segments


def read_json_sequence(chunks, max_bytes=65536):
    for start, frame in segments(chunks, max_bytes):
        if not frame.endswith(b'\n'):
            raise CorpusError('unterminated JSON text', start)
        yield text_record(json_value(frame, start), start)
