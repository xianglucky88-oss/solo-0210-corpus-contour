# Corpus Contour

面向训练语料导入的流式读取库。入口接收可迭代的 `bytes` 块，按记录产出结果。块可以落在 UTF-8 字符、CSV 引号、JSON 转义、行尾或帧头中间。

```python
from corpus_contour.ndjson import read_ndjson

chunks = [b'{"id":"a","te', b'xt":"hello","labels":["topic"]}\n']
for item in read_ndjson(chunks):
    print(item.sample, item.text, item.labels, item.offset)
```

| 数据 | 入口模块 |
| --- | --- |
| NDJSON、带记录分隔符的 JSON 序列、顶层 JSON 数组 | `ndjson`、`json_sequence`、`json_array` |
| CSV、BIO 标注、字符区间标注 | `csv_corpus`、`tagged_corpus`、`span_corpus` |
| 带长度的文本帧、围栏代码对、字幕 | `envelope`、`code_pairs`、`captions` |
| 词表、Token ID 序列、对话轮次和分片 | `vocab`、`id_sequences`、`conversations`、`shards` |

JSON 和 CSV 语料使用 `TextRecord`。格式错误的 `CorpusError.offset` 是从 0 起算的字节位置。各入口的 `max_bytes` 默认为 65,536，按相应格式的行、帧或块边界检查预算。交错对话还受同时打开的对话数限制。迭代过程中遇到坏记录会抛错，先前产出的记录仍可使用。

## 可恢复的 NDJSON 分片索引

```python
from corpus_contour.index_ingest import ingest_ndjson
from corpus_contour.index_store import CorpusIndex

with CorpusIndex('train.sqlite3') as index:
    progress = ingest_ndjson(index, 'train-v1', 'train.ndjson', shards=8,
                             batch_size=256, max_batches=1)
    for shard, record in index.records('train-v1', shard=2):
        print(shard, record.sample, record.offset)
```

删除 `max_batches` 并用同一来源 ID 再次运行即可导完文件。来源必须是不可变的普通文件。每次打开时用 SHA-256 校验已登记版本，每批提交前检查打开文件的元数据。分片数和行长度上限在首次登记后固定，事务同时提交记录与绝对字节游标。坏记录或重复样本回滚所在批次，其他进程抢先提交会触发 `ConcurrentImport`。按分片读出的记录仍按原始偏移排列。

每次调用需要通读文件做版本校验，随后只解析游标之后所需的记录。解析工作内存受读取块大小、行长度和每批记录数限制，索引与已导入记录存于 SQLite。

## Linux

在仓库根目录使用 Python 3.11.2 执行 `python3 -B -m unittest discover -s tests -v`。只用标准库。容器运行方式见下方。

```sh
docker build -t corpus-contour .
docker run --rm --network none corpus-contour
```
