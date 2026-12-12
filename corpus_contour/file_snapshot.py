"""Bind an import checkpoint to exactly one file revision."""
from dataclasses import dataclass
from hashlib import sha256
from os import fstat
from stat import S_ISREG


class SourceChanged(ValueError):
    """The registered revision no longer describes the source file."""


def _signature(stream):
    info = fstat(stream.fileno())
    if not S_ISREG(info.st_mode):
        raise ValueError('expected a regular source file')
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@dataclass(frozen=True, slots=True)
class FileSnapshot:
    digest: str
    size: int
    signature: tuple

    @classmethod
    def capture(cls, stream):
        initial = _signature(stream)
        stream.seek(0)
        digest = sha256()
        while block := stream.read(1 << 20):
            digest.update(block)
        snapshot = cls(digest.hexdigest(), initial[2], initial)
        snapshot.verify(stream)
        return snapshot

    def verify(self, stream):
        if _signature(stream) != self.signature:
            raise SourceChanged('source changed while importing')
