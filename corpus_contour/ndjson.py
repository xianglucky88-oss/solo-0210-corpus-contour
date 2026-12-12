"""One model-training record per nonempty JSON line."""
from .limits import CorpusError
from .lines import line_frames
from .json_value import json_value
from .records import text_record


def record_frames(chunks, max_bytes=65536, *, base_offset=0):
    frames = iter(line_frames(chunks, max_bytes))
    while True:
        try:
            start, end, line = next(frames)
        except StopIteration:
            return
        except CorpusError as exc:
            if not base_offset:
                raise
            raise CorpusError(exc.reason, base_offset + exc.offset) from exc
        if line.strip():
            absolute = base_offset + start
            yield base_offset + end, text_record(json_value(line, absolute), absolute)


def read_ndjson(chunks, max_bytes=65536):
    for _, record in record_frames(chunks, max_bytes):
        yield record
