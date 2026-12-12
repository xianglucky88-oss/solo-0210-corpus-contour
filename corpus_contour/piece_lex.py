"""Lex a line of tab-separated tokens with backslash escapes."""
from .limits import CorpusError


def pieces(text, offset):
    chars = []
    escaped = False
    for char in text:
        if escaped:
            translations = {'t': '\t', 'n': '\n', '\\': '\\'}
            if char not in translations:
                raise CorpusError('invalid piece escape', offset)
            chars.append(translations[char])
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == '\t':
            yield ''.join(chars)
            chars.clear()
        else:
            chars.append(char)
    if escaped:
        raise CorpusError('truncated piece escape', offset)
    yield ''.join(chars)
