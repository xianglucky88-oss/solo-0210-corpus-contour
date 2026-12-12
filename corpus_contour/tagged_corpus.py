"""Read token-tag sentence blocks for entity-model training."""
from .bio_tags import entities
from .block_lines import blocks
from .limits import CorpusError
from .text_line import text_line


def read_tagged(chunks, max_bytes=65536):
    for block in blocks(chunks, max_bytes):
        words, tags = [], []
        for offset, line in block:
            token, sep, tag = text_line(line, offset).partition('\t')
            if not token or not sep or '\t' in tag:
                raise CorpusError('expected token and tag', offset)
            words.append(token)
            tags.append((offset, tag))
        yield tuple(words), tuple(entities(tags))
