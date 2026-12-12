"""Read a strict JSON record with duplicate-key rejection."""
import json
from .limits import CorpusError


def unique_pairs(items):
    output = {}
    for key, value in items:
        if key in output:
            raise ValueError(f'duplicate JSON key {key!r}')
        output[key] = value
    return output


def unexpected_constant(token):
    raise ValueError(f'non-standard JSON value {token}')


def json_value(raw, offset):
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs,
                          parse_constant=unexpected_constant)
    except (ValueError, RecursionError) as exc:
        raise CorpusError('invalid JSON value', offset) from exc
