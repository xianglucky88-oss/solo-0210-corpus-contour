"""Iterate the objects of a JSON training export."""
from .array_frames import object_elements
from .json_value import json_value
from .records import text_record


def read_json_array(chunks, max_bytes=65536):
    for start, frame in object_elements(chunks, max_bytes):
        yield text_record(json_value(frame, start), start)
