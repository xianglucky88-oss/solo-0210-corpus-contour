"""Read a simple WebVTT training subset with optional cue identifiers."""
from .block_lines import blocks
from .caption_timing import cue_times
from .limits import CorpusError
from .text_line import text_line


def read_captions(chunks, max_bytes=65536):
    source = blocks(chunks, max_bytes)
    head = next(source, ())
    if len(head) != 1 or head[0][1] != b'WEBVTT':
        raise CorpusError('missing WEBVTT signature', 0)
    for block in source:
        lines = [text_line(raw, offset) for offset, raw in block]
        index = int(' --> ' not in lines[0])
        if len(lines) <= index + 1:
            raise CorpusError('incomplete cue', block[0][0])
        start, stop = cue_times(lines[index], block[index][0])
        yield (lines[0] if index else None, start, stop, '\n'.join(lines[index + 1:]))
