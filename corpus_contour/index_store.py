"""Transactional persistence of absolute checkpoints and sharded records."""
from contextlib import contextmanager
from dataclasses import dataclass
from json import dumps, loads
import sqlite3

from .file_snapshot import SourceChanged
from .limits import CorpusError
from .records import TextRecord

_SCHEMA = '''
CREATE TABLE IF NOT EXISTS sources (
    source TEXT PRIMARY KEY,
    digest TEXT NOT NULL,
    byte_size INTEGER NOT NULL,
    shards INTEGER NOT NULL,
    max_bytes INTEGER NOT NULL,
    cursor INTEGER NOT NULL DEFAULT 0,
    imported INTEGER NOT NULL DEFAULT 0,
    complete INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS records (
    source TEXT NOT NULL REFERENCES sources(source),
    start INTEGER NOT NULL,
    shard INTEGER NOT NULL,
    sample TEXT NOT NULL,
    text TEXT NOT NULL,
    labels TEXT NOT NULL,
    PRIMARY KEY(source, start),
    UNIQUE(source, sample)
);
CREATE INDEX IF NOT EXISTS records_by_shard ON records(source, shard, start);
'''


@dataclass(frozen=True, slots=True)
class Progress:
    offset: int
    imported: int
    complete: bool


class ConcurrentImport(RuntimeError):
    """Another importer has advanced this source's cursor."""


class CorpusIndex:
    def __init__(self, database):
        self._db = sqlite3.connect(database)
        try:
            self._db.execute('PRAGMA foreign_keys = ON')
            self._db.executescript(_SCHEMA)
        except BaseException:
            self._db.close()
            raise

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def _transaction(self):
        self._db.execute('BEGIN IMMEDIATE')
        with self._db:
            yield

    def register(self, source, snapshot, shards, max_bytes):
        with self._transaction():
            config = snapshot.digest, snapshot.size, shards, max_bytes
            self._db.execute('INSERT OR IGNORE INTO sources '
                             '(source,digest,byte_size,shards,max_bytes) VALUES(?,?,?,?,?)',
                             (source, *config))
            saved = self._db.execute('SELECT digest,byte_size,shards,max_bytes FROM sources WHERE source=?',
                                     (source,)).fetchone()
            if saved[:2] != config[:2]:
                raise SourceChanged('source ID already registered to a different file revision')
            if saved[2:] != config[2:]:
                raise ValueError('import configuration differs from registered source')
            return self.progress(source)

    def progress(self, source):
        row = self._db.execute('SELECT cursor,imported,complete FROM sources WHERE source=?',
                               (source,)).fetchone()
        if row is None:
            raise KeyError(source)
        return Progress(row[0], row[1], bool(row[2]))

    def write_batch(self, source, previous, rows, offset, complete, verify):
        with self._transaction():
            if self.progress(source) != previous:
                raise ConcurrentImport(source)
            for shard, record in rows:
                try:
                    self._db.execute('INSERT INTO records VALUES(?,?,?,?,?,?)',
                                     (source, record.offset, shard, record.sample,
                                      record.text, dumps(record.labels)))
                except sqlite3.IntegrityError as exc:
                    raise CorpusError('duplicate sample', record.offset) from exc
            verify()
            progress = Progress(offset, previous.imported + len(rows), complete)
            self._db.execute('UPDATE sources SET cursor=?,imported=?,complete=? WHERE source=?',
                             (progress.offset, progress.imported, progress.complete, source))
            return progress

    def records(self, source, shard=None):
        args = (source,) if shard is None else (source, shard)
        clause = '' if shard is None else ' AND shard=?'
        query = 'SELECT shard,start,sample,text,labels FROM records WHERE source=?' + clause + ' ORDER BY start'
        cursor = self._db.execute(query, args)
        try:
            for bucket, start, sample, text, labels in cursor:
                yield bucket, TextRecord(sample, text, tuple(loads(labels)), start)
        finally:
            cursor.close()
