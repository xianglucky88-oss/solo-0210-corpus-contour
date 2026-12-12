"""Error contract shared by streaming readers."""


class CorpusError(ValueError):
    def __init__(self, message, offset):
        self.reason = message
        self.offset = offset
        super().__init__(f'{message} at byte {offset}')


def check_limit(size, maximum, offset):
    if size > maximum:
        raise CorpusError('record exceeds budget', offset)
