"""Group an interleaved turn stream into ordered training conversations."""
from .json_value import json_value
from .limits import CorpusError, check_limit
from .lines import byte_lines


def read_conversations(chunks, max_bytes=65536, max_open=128):
    sessions = {}
    for offset, line in byte_lines(chunks, max_bytes):
        item = json_value(line, offset)
        if not isinstance(item, dict) or not isinstance(item.get('session'), str):
            raise CorpusError('invalid session identifier', offset)
        key = item['session']
        if item.get('close') is True:
            if key not in sessions:
                raise CorpusError('close for missing session', offset)
            turns, _ = sessions.pop(key)
            if turns[-1][0] != 'assistant':
                raise CorpusError('missing assistant reply', offset)
            yield key, tuple(turns)
            continue
        if key not in sessions:
            check_limit(len(sessions) + 1, max_open, offset)
            sessions[key] = ([], 0)
        turns, used = sessions[key]
        role = 'assistant' if len(turns) % 2 else 'user'
        if item.get('role') != role or not isinstance(item.get('text'), str):
            raise CorpusError('invalid turn', offset)
        check_limit(used + len(line), max_bytes, offset)
        turns.append((role, item['text']))
        sessions[key] = turns, used + len(line)
    if sessions:
        raise CorpusError('unclosed conversations', offset)
