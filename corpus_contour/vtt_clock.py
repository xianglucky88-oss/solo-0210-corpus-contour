"""Parse fixed-precision VTT timestamps without floating-point drift."""
import re
from .limits import CorpusError

_TIME = re.compile(r'(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})', re.ASCII)


def millis(lexeme, offset):
    match = _TIME.fullmatch(lexeme)
    if not match or len(match.group(1) or '') > 12:
        raise CorpusError('invalid caption timestamp', offset)
    hour, minute, second, milli = (int(x or '0') for x in match.groups())
    return ((hour * 60 + minute) * 60 + second) * 1000 + milli
