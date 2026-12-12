"""Training record contract used by the JSON stream readers."""
from dataclasses import dataclass
from .limits import CorpusError


@dataclass(frozen=True, slots=True)
class TextRecord:
    sample: str
    text: str
    labels: tuple[str, ...]
    offset: int


def text_record(obj, offset):
    if not isinstance(obj, dict):
        raise CorpusError('expected a record object', offset)
    sample, text, labels = obj.get('id'), obj.get('text'), obj.get('labels', [])
    if not isinstance(sample, str) or not sample or not isinstance(text, str):
        raise CorpusError('invalid record id or text', offset)
    if not isinstance(labels, list) or not all(isinstance(x, str) for x in labels):
        raise CorpusError('invalid record labels', offset)
    return TextRecord(sample, text, tuple(labels), offset)
