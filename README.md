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

## Linux

在仓库根目录使用 Python 3.11.2 执行 `python3 -B -m unittest discover -s tests -v`。只用标准库。容器运行方式见下方。

```sh
docker build -t corpus-contour .
docker run --rm --network none corpus-contour
```
