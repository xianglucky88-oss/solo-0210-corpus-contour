"""Decode a corpus of line-framed model token IDs against a vocabulary."""
from .limits import CorpusError
from .lines import byte_lines


def read_id_sequences(chunks, vocabulary, max_bytes=65536):
    for offset, line in byte_lines(chunks, max_bytes):
        decoded = []
        for token in line.split():
            if not token.isdigit() or len(token) > 18:
                raise CorpusError('invalid token ID', offset)
            identity = int(token)
            if identity not in vocabulary:
                raise CorpusError('unknown token ID', offset)
            decoded.append(vocabulary[identity])
        yield tuple(decoded)
