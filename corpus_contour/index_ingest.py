"""Resume NDJSON imports at committed byte boundaries."""
from itertools import islice

from .file_snapshot import FileSnapshot
from .index_store import CorpusIndex
from .limits import CorpusError
from .ndjson import record_frames
from .shards import shard_for


def _route(record, shards):
    try:
        # JSON escape sequences can produce lone surrogate code points.
        record.text.encode('utf-8')
        for label in record.labels:
            label.encode('utf-8')
        return shard_for(record.sample, shards), record
    except UnicodeEncodeError as exc:
        raise CorpusError('invalid Unicode scalar value', record.offset) from exc


def ingest_ndjson(index: CorpusIndex, source, path, *, shards=1, max_bytes=65536,
                  batch_size=512, chunk_size=65536, max_batches=None):
    """Import an immutable file in atomic batches and return its persisted progress."""
    if not isinstance(source, str) or not source:
        raise ValueError('expected a nonempty source ID')
    options = (shards, max_bytes, batch_size, chunk_size)
    if any(type(value) is not int or not 1 <= value < 1 << 63 for value in options):
        raise ValueError('import sizes must be positive integers within SQLite integer range')
    if max_batches is not None and (type(max_batches) is not int or max_batches < 1):
        raise ValueError('max_batches must be a positive integer')

    with open(path, 'rb') as stream:
        snapshot = FileSnapshot.capture(stream)
        progress = index.register(source, snapshot, shards, max_bytes)
        if progress.complete:
            return progress
        stream.seek(progress.offset)
        chunks = iter(lambda: stream.read(chunk_size), b'')
        records = record_frames(chunks, max_bytes, base_offset=progress.offset)
        batches = 0
        while max_batches is None or batches < max_batches:
            batch = list(islice(records, batch_size))
            complete = len(batch) < batch_size or batch[-1][0] == snapshot.size
            offset = snapshot.size if complete else batch[-1][0]
            rows = [_route(record, shards) for _, record in batch]
            progress = index.write_batch(source, progress, rows, offset, complete,
                                         lambda: snapshot.verify(stream))
            if complete:
                break
            batches += 1
        return progress
