"""Blob storage for generated files (already encrypted by the caller): local disk, or the
database for hosts without a persistent disk (BLOB_BACKEND=db)."""

import os
import re
import tempfile
from pathlib import Path
from typing import Protocol

from sqlalchemy import Engine, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from jyotish_server.db.models import Blob

_KEY = re.compile(r"^[a-z0-9][a-z0-9/_.-]{0,127}$")


class BlobStore(Protocol):
    def put(self, key: str, data: bytes) -> None: ...
    def get(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...


class LocalBlobStore:
    """Files under ``root``. Writes are atomic (temp file + rename), never half-written."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        if not _KEY.match(key) or ".." in key:
            raise ValueError(f"invalid blob key {key!r}")
        path = (self._root / key).resolve()
        if self._root not in path.parents:
            raise ValueError(f"blob key escapes the store: {key!r}")
        return path

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class DbBlobStore:
    """Rows of the ``blobs`` table. Each call is its own short transaction, like a file write."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @staticmethod
    def _check(key: str) -> str:
        if not _KEY.match(key) or ".." in key:
            raise ValueError(f"invalid blob key {key!r}")
        return key

    def put(self, key: str, data: bytes) -> None:
        stmt = insert(Blob).values(key=self._check(key), data=data)
        with Session(self._engine) as session, session.begin():
            session.execute(
                stmt.on_conflict_do_update(index_elements=[Blob.key], set_={"data": data})
            )

    def get(self, key: str) -> bytes:
        with Session(self._engine) as session:
            blob = session.get(Blob, self._check(key))
        if blob is None:
            raise FileNotFoundError(key)
        return blob.data

    def delete(self, key: str) -> None:
        with Session(self._engine) as session, session.begin():
            session.execute(delete(Blob).where(Blob.key == self._check(key)))
