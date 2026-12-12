"""Extract training pairs of source and expected output blocks."""
from .fences import fenced_blocks
from .limits import CorpusError
from .text_line import text_line


def read_code_pairs(chunks, max_bytes=65536):
    source = None
    for start, language, body in fenced_blocks(chunks, max_bytes):
        text = '\n'.join(text_line(line, offset) for offset, line in body)
        if language == b'output':
            if source is None:
                raise CorpusError('output without a source block', start)
            yield (*source, text)
            source = None
        elif source is None:
            source = (start, text_line(language, start + 3), text)
        else:
            raise CorpusError('missing output for source block', source[0])
    if source is not None:
        raise CorpusError('missing output for source block', source[0])
