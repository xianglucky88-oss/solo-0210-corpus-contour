import unittest
from corpus_contour.captions import read_captions
from corpus_contour.code_pairs import read_code_pairs
from corpus_contour.conversations import read_conversations
from corpus_contour.csv_corpus import read_csv
from corpus_contour.envelope import read_envelopes
from corpus_contour.id_sequences import read_id_sequences
from corpus_contour.json_array import read_json_array
from corpus_contour.json_sequence import read_json_sequence
from corpus_contour.limits import CorpusError
from corpus_contour.ndjson import read_ndjson
from corpus_contour.shards import route
from corpus_contour.span_corpus import annotate_text
from corpus_contour.tagged_corpus import read_tagged
from corpus_contour.vocab import read_vocab


class Records(unittest.TestCase):
    def check_splits(self, reader, raw):
        expected = list(reader([raw]))
        self.assertEqual(expected, list(reader(bytes([b]) for b in raw)))
        for i in range(len(raw) + 1):
            self.assertEqual(expected, list(reader([raw[:i], b'', raw[i:]])), i)
        return expected

    def check_error(self, reader, raw, pattern):
        errors = []
        for chunks in ([raw], [bytes([b]) for b in raw]):
            with self.assertRaisesRegex(CorpusError, pattern) as context:
                list(reader(chunks))
            errors.append(context.exception.offset)
        self.assertEqual(*errors)

    def test_ndjson(self):
        raw = b'{"id":"a","text":"hi"}\r\n\r\n{"id":"b","text":"ok","labels":["x"]}'
        a, b = self.check_splits(read_ndjson, raw)
        self.assertEqual((a.sample, b.labels, b.offset), ('a', ('x',), raw.rindex(b'{')))
        self.assertEqual(list(route([a], 7)), list(route([a], 7)))
        self.check_error(read_ndjson, b'{"id":"a","id":"b","text":""}', 'invalid JSON')

    def test_json_sequence(self):
        raw = '\x1e{\n"id":"x", "text":"雪"\n}\n'.encode()
        record, = self.check_splits(read_json_sequence, raw)
        self.assertEqual((record.text, record.offset), ('雪', 1))
        self.check_error(read_json_sequence, raw[:-1], 'unterminated')

    def test_json_array(self):
        raw = br'[{"id":"1","text":"[\"]"}, {"id":"2","text":"u","labels":["}"]}]'
        a, b = self.check_splits(read_json_array, raw)
        self.assertEqual((a.text, b.labels), ('["]', ('}',)))
        self.check_error(read_json_array, raw[:-1], 'truncated')
        self.check_error(read_json_array, raw[:-1] + b',]', 'invalid record array')

    def test_csv(self):
        raw = 'label,text,id\r\nX,"雪,\n""日""",A\r\n,B,Z'.encode()
        a, z = self.check_splits(read_csv, raw)
        self.assertEqual((a.text, a.sample, z.labels), ('雪,\n"日"', 'A', ()))
        self.check_error(read_csv, b'id,text,label\n1,"no', 'unterminated')

    def test_bio(self):
        actual = self.check_splits(read_tagged, b'Old\tB-CITY\nTown\tI-CITY\n.\tO\n\nEnd\tO\n')
        self.assertEqual(actual, [(('Old', 'Town', '.'), ((0, 2, 'CITY'),)), (('End',), ())])
        self.check_error(read_tagged, b'Bad\tI-CITY', 'invalid BIO')

    def test_span_projection(self):
        raw = 'A⚑雪'.encode()
        parts = [raw[i:i + 1] for i in range(len(raw))]
        self.assertEqual(annotate_text(parts, [(1, 3, 'x')]), ('A⚑雪', ((1, 7, 'x'),)))
        with self.assertRaisesRegex(CorpusError, 'truncated UTF-8'):
            annotate_text(parts[:-1], [])

    def test_fenced_pairs(self):
        raw = b'text\n```python\nprint(1)\n```\n```output\n1\n```\n'
        self.assertEqual(self.check_splits(read_code_pairs, raw), [(5, 'python', 'print(1)', '1')])
        self.check_error(read_code_pairs, raw[:-4], 'unterminated')

    def test_document_envelope(self):
        head = b'document-id: x\r\ncontent-length: 3\r\n\r\n'
        raw = head + '雪'.encode()
        self.assertEqual(self.check_splits(read_envelopes, raw * 2),
                         [('x', '雪', len(head)), ('x', '雪', len(raw) + len(head))])
        self.check_error(read_envelopes, raw[:-1], 'truncated payload')

    def test_caption(self):
        raw = b'WEBVTT\n\ncue-7\n00:00.001 --> 00:02.010\nhello\nworld\n'
        self.assertEqual(self.check_splits(read_captions, raw), [('cue-7', 1, 2010, 'hello\nworld')])

    def test_token_export(self):
        vocab = read_vocab([b'0\thello\n', b'1\t\\t\n'])
        self.assertEqual(self.check_splits(lambda x: read_id_sequences(x, vocab), b'1 0\n0'),
                         [('\t', 'hello'), ('hello',)])
        self.check_error(lambda x: read_id_sequences(x, vocab), b'0 2', 'unknown token ID')

    def test_interleaved_turns(self):
        raw = (b'{"session":"a","role":"user","text":"A"}\n'
               b'{"session":"b","role":"user","text":"B"}\n'
               b'{"session":"a","role":"assistant","text":"X"}\n'
               b'{"session":"a","close":true}\n'
               b'{"session":"b","role":"assistant","text":"Y"}\n'
               b'{"session":"b","close":true}\n')
        self.assertEqual(self.check_splits(read_conversations, raw)[0],
                         ('a', (('user', 'A'), ('assistant', 'X'))))
        self.check_error(read_conversations, raw.rsplit(b'\n', 2)[0], 'unclosed')

    def test_record_budgets(self):
        self.check_error(lambda s: read_json_array(s, 5), b'[{"id":"a","text":"x"}]', 'exceeds budget')
        self.check_error(lambda s: read_ndjson(s, 4), b'{"id":"a","text":"x"}', 'exceeds budget')
