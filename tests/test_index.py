import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from corpus_contour.file_snapshot import SourceChanged
from corpus_contour.index_ingest import ingest_ndjson
from corpus_contour.index_store import ConcurrentImport, CorpusIndex, Progress
from corpus_contour.limits import CorpusError
from corpus_contour.shards import shard_for


def row(sample):
    return json.dumps({'id': sample, 'text': '语料', 'labels': ['中文']}, ensure_ascii=False).encode()


class IndexTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name) / 'corpus.ndjson'
        self.db = Path(directory.name) / 'corpus.db'

    def test_restart_preserves_offsets_and_shard_order(self):
        a, b, c = row('a'), row('b'), row('c')
        prefix = a + b'\r\n\r\n' + b + b'\n'
        self.data.write_bytes(prefix + c)
        with CorpusIndex(self.db) as index:
            self.assertEqual(ingest_ndjson(index, 'train', self.data, shards=3, batch_size=2,
                                          chunk_size=1, max_batches=1), Progress(len(prefix), 2, False))
        with CorpusIndex(self.db) as index:
            expected = Progress(self.data.stat().st_size, 3, True)
            self.assertEqual(ingest_ndjson(index, 'train', self.data, shards=3, batch_size=1), expected)
            self.assertEqual(ingest_ndjson(index, 'train', self.data, shards=3), expected)
            records = list(index.records('train'))
            self.assertEqual([(r.sample, r.offset, r.text, r.labels) for _, r in records],
                             [(name, offset, '语料', ('中文',)) for name, offset in
                              [('a', 0), ('b', len(a) + 4), ('c', len(prefix))]])
            for shard in range(3):
                self.assertEqual(list(index.records('train', shard)),
                                 [(s, r) for s, r in records if shard_for(r.sample, 3) == shard == s])

    def test_duplicate_rolls_back_only_pending_batch(self):
        a, b = row('a') + b'\n', row('b') + b'\n'
        self.data.write_bytes(a + b + a)
        with CorpusIndex(self.db) as index:
            ingest_ndjson(index, 'train', self.data, batch_size=1, max_batches=1)
            with self.assertRaises(CorpusError) as caught:
                ingest_ndjson(index, 'train', self.data, batch_size=2)
            self.assertEqual(caught.exception.offset, len(a + b))
            self.assertEqual(index.progress('train'), Progress(len(a), 1, False))
            self.assertEqual([record.sample for _, record in index.records('train')], ['a'])

    def test_absolute_error_offset_on_resume(self):
        prefix = row('a') + b'\n'
        for name, invalid in [('broken', b'{\n'), ('oversize', b'x' * 150),
                              ('surrogate', b'{"id":"bad","text":"\\ud800"}')]:
            with self.subTest(name=name), CorpusIndex(self.db) as index:
                self.data.write_bytes(prefix + b'\n\n' + invalid)
                ingest_ndjson(index, name, self.data, batch_size=1, max_batches=1, max_bytes=100)
                with self.assertRaises(CorpusError) as caught:
                    ingest_ndjson(index, name, self.data, max_bytes=100, chunk_size=7)
                self.assertEqual(caught.exception.offset, len(prefix) + 2)
                self.assertEqual(index.progress(name), Progress(len(prefix), 1, False))

    def test_revision_config_and_stale_progress(self):
        self.data.write_bytes(row('a'))
        with CorpusIndex(self.db) as index, CorpusIndex(self.db) as stale:
            ingest_ndjson(index, 'train', self.data, shards=2)
            with self.assertRaises(ConcurrentImport):
                stale.write_batch('train', Progress(0, 0, False), [], 0, False, self.fail)
            with self.assertRaises(ValueError):
                ingest_ndjson(index, 'train', self.data, shards=3)
            self.data.write_bytes(row('b'))
            with self.assertRaises(SourceChanged):
                ingest_ndjson(index, 'train', self.data, shards=2)

    def test_empty_and_trailing_blank_lines_checkpoint_at_eof(self):
        for data in (b'', b'\n\r\n', row('a') + b'\n\n\r\n'):
            with self.subTest(data=data), CorpusIndex(':memory:') as index:
                self.data.write_bytes(data)
                self.assertEqual(ingest_ndjson(index, 'train', self.data, batch_size=1),
                                 Progress(len(data), int(b'id' in data), True))
