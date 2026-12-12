"""Check BIO entity continuity and emit half-open token ranges."""
from .limits import CorpusError


def entities(tags):
    current = None
    for index, (offset, tag) in enumerate(tags):
        mode, _, label = tag.partition('-')
        if mode == 'I' and label and current and current[1] == label:
            continue
        if current:
            yield current[0], index, current[1]
        current = None
        if mode == 'B' and label:
            current = index, label
        elif tag != 'O':
            raise CorpusError('invalid BIO transition', offset)
    if current:
        yield current[0], len(tags), current[1]
