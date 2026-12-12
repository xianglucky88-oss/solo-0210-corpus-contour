"""Read CSV id/text/label columns into training record objects."""
from .columns import projection
from .csv_rows import csv_rows
from .limits import CorpusError
from .records import text_record


def read_csv(chunks, max_bytes=65536):
    rows = csv_rows(chunks, max_bytes)
    head = next(rows, None)
    if head is None:
        return
    offset, header = head
    identity, text, label = projection(header, ('id', 'text', 'label'), offset)
    for offset, fields in rows:
        if len(fields) != len(header):
            raise CorpusError('CSV row width mismatch', offset)
        yield text_record({'id': fields[identity], 'text': fields[text],
                           'labels': [fields[label]] if fields[label] else []}, offset)
