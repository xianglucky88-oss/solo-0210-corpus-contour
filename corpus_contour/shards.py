"""Route decoded records to deterministic corpus shards."""
from hashlib import blake2b


def route(records, count):
    if count <= 0:
        raise ValueError('shard count must be positive')
    for record in records:
        key = record.sample.encode('utf-8')
        bucket = int.from_bytes(blake2b(key, digest_size=8).digest(), 'little') % count
        yield bucket, record
