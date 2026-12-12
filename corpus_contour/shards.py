"""Route decoded records to deterministic corpus shards."""
from hashlib import blake2b


def shard_for(sample, count):
    key = sample.encode('utf-8')
    return int.from_bytes(blake2b(key, digest_size=8).digest(), 'little') % count


def route(records, count):
    if count <= 0:
        raise ValueError('shard count must be positive')
    for record in records:
        yield shard_for(record.sample, count), record
