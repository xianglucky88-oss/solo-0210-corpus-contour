"""Bounded copying from an iterable of arbitrary byte chunks."""
from .limits import CorpusError, check_limit


class ByteCursor:
    def __init__(self, chunks):
        self._chunks = iter(chunks)
        self._chunk = b''
        self._index = 0
        self.offset = 0

    def _available(self):
        while self._index == len(self._chunk):
            self._chunk = next(self._chunks, None)
            self._index = 0
            if self._chunk is None:
                self._chunk = b''
                return False
        return True

    def _step(self, amount):
        start = self._index
        self._index += amount
        self.offset += amount
        return self._chunk[start:self._index]

    def line(self, maximum):
        output = bytearray()
        start = self.offset
        while self._available():
            newline = self._chunk.find(b'\n', self._index)
            stop = len(self._chunk) if newline < 0 else newline + 1
            check_limit(len(output) + stop - self._index, maximum, start)
            output.extend(self._step(stop - self._index))
            if newline >= 0:
                return bytes(output[:-1]).removesuffix(b'\r')
        if output:
            raise CorpusError('truncated header', start)
        return None

    def exact(self, size):
        result = bytearray()
        while len(result) < size and self._available():
            count = min(size - len(result), len(self._chunk) - self._index)
            result.extend(self._step(count))
        if len(result) != size:
            raise CorpusError('truncated payload', self.offset)
        return bytes(result)
