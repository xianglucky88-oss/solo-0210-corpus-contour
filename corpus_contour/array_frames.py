"""Frame object elements of a top-level JSON array without loading it."""
from .limits import CorpusError, check_limit


def object_elements(chunks, maximum):
    phase = 'start'
    current = bytearray()
    depth = 0
    string = escaped = False
    offset = 0
    for chunk in chunks:
        for byte in chunk:
            if depth:
                check_limit(len(current) + 1, maximum, start)
                current.append(byte)
                if string:
                    if escaped:
                        escaped = False
                    elif byte == 92:
                        escaped = True
                    elif byte == 34:
                        string = False
                elif byte == 34:
                    string = True
                elif byte in (123, 91):
                    depth += 1
                elif byte in (125, 93):
                    depth -= 1
                    if not depth:
                        yield start, bytes(current)
                        current.clear()
                        phase = 'comma'
            elif byte not in b' \t\r\n':
                if phase == 'start' and byte == 91:
                    phase = 'first'
                elif phase in ('first', 'comma') and byte == 93:
                    phase = 'done'
                elif phase == 'comma' and byte == 44:
                    phase = 'next'
                elif phase in ('first', 'next') and byte == 123:
                    start = offset
                    check_limit(1, maximum, start)
                    current.append(byte)
                    depth = 1
                else:
                    raise CorpusError('invalid record array', offset)
            offset += 1
    if depth or phase != 'done':
        raise CorpusError('truncated record array', offset)
