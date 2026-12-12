"""Read a stable token vocabulary with collision checks."""
from .limits import CorpusError
from .lines import byte_lines
from .piece_lex import pieces
from .text_line import text_line


def read_vocab(chunks, max_bytes=65536):
    vocab = {}
    tokens = set()
    for offset, raw in byte_lines(chunks, max_bytes):
        fields = list(pieces(text_line(raw, offset), offset))
        if len(fields) != 2 or not fields[0].isascii() or not fields[0].isdigit() or len(fields[0]) > 18:
            raise CorpusError('expected id and token', offset)
        index, token = int(fields[0]), fields[1]
        if index in vocab or token in tokens or not token:
            raise CorpusError('duplicate id, duplicate token or empty token', offset)
        vocab[index] = token
        tokens.add(token)
    return vocab
