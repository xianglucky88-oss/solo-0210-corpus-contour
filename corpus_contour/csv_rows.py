"""Incremental CSV rows, including doubled quotes and quoted newlines."""
from .limits import CorpusError, check_limit
from .units import utf8_units


def csv_rows(chunks, maximum):
    fields, field = [], []
    mode = 'start'
    start = end = 0
    after_cr = False
    for char, offset, end in utf8_units(chunks):
        if after_cr:
            after_cr = False
            if char == '\n':
                start = end
                continue
        check_limit(end - start, maximum, start)
        if mode == 'quote':
            if char == '"':
                mode = 'close'
            else:
                field.append(char)
        elif mode == 'close' and char == '"':
            field.append(char)
            mode = 'quote'
        elif char in ',\r\n':
            fields.append(''.join(field))
            field.clear()
            mode = 'start'
            if char != ',':
                yield start, tuple(fields)
                fields.clear()
                start = end
                after_cr = char == '\r'
        elif mode == 'start' and char == '"':
            mode = 'quote'
        elif mode == 'close' or char == '"':
            raise CorpusError('invalid CSV quoting', offset)
        else:
            field.append(char)
            mode = 'plain'
    if mode == 'quote':
        raise CorpusError('unterminated CSV quote', end)
    if fields or mode != 'start':
        yield start, (*fields, ''.join(field))
