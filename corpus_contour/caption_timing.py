"""Validate the interval declared by a caption cue."""
from .limits import CorpusError
from .vtt_clock import millis


def cue_times(line, offset):
    left, sep, right = line.partition(' --> ')
    if not sep:
        raise CorpusError('missing cue timing', offset)
    right = right.split()
    if len(right) != 1:
        raise CorpusError('expected one cue end', offset)
    start, stop = millis(left, offset), millis(right[0], offset)
    if start >= stop:
        raise CorpusError('empty or reversed cue', offset)
    return start, stop
