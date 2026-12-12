"""One model-training record per nonempty JSON line."""
from .lines import byte_lines
from .json_value import json_value
from .records import text_record


def read_ndjson(chunks, max_bytes=65536):
    for start, line in byte_lines(chunks, max_bytes):
        if line.strip():
            yield text_record(json_value(line, start), start)
