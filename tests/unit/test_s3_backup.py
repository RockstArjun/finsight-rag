"""Unit tests for PostgreSQL S3 backup and restore tooling."""

from __future__ import annotations

import hashlib
import io
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from ops.backup.s3_backup import BackupError, create_backup_and_upload, download_and_restore


class _FakeS3:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], tuple[bytes, dict[str, str]]] = {}

    def upload_file(self, filename: str, bucket: str, key: str, ExtraArgs=None) -> None:
        data = Path(filename).read_bytes()
        metadata = dict((ExtraArgs or {}).get("Metadata") or {})
        self.objects[(bucket, key)] = (data, metadata)

    def list_objects_v2(self, *, Bucket: str, Prefix: str) -> dict:
        contents = [
            {"Key": k, "LastModified": datetime.now(UTC)}
            for (b, k) in self.objects
            if b == Bucket and k.startswith(Prefix)
        ]
        return {"Contents": contents}

    def get_object(self, *, Bucket: str, Key: str) -> dict:
        data, metadata = self.objects[(Bucket, Key)]
        return {"Body": io.BytesIO(data), "Metadata": metadata}


def test_backup_and_restore_roundtrip_verifies_checksum() -> None:
    s3 = _FakeS3()
    sql_dump = (
        b"\\restrict abc\n"
        b"SET transaction_timeout = 0;\n"
        b"-- dump\nCREATE TABLE IF NOT EXISTS sample (id INT);\n"
        b"\\unrestrict abc\n"
    )

    def fake_pg_dump(cmd, capture_output=True, check=False):
        assert cmd[0] == "pg_dump"
        return subprocess.CompletedProcess(cmd, 0, stdout=sql_dump, stderr=b"")

    uploaded = create_backup_and_upload(
        dsn="postgresql://postgres:postgres@localhost:5432/finsight",
        bucket="finsight-floci-backups",
        s3_client=s3,
        runner=fake_pg_dump,
    )
    assert uploaded["bytes"] == len(sql_dump)
    assert uploaded["sha256"] == hashlib.sha256(sql_dump).hexdigest()

    restored_inputs: list[bytes] = []

    def fake_psql(cmd, input=b"", capture_output=True, check=False):
        assert cmd[0] == "psql"
        restored_inputs.append(input)
        return subprocess.CompletedProcess(cmd, 0, stdout=b"", stderr=b"")

    restored = download_and_restore(
        dsn="postgresql://postgres:postgres@localhost:5432/finsight",
        bucket="finsight-floci-backups",
        s3_client=s3,
        runner=fake_psql,
    )
    assert restored["key"] == uploaded["key"]
    assert restored_inputs == [b"-- dump\nCREATE TABLE IF NOT EXISTS sample (id INT);\n"]

    # Tampered metadata triggers checksum error before psql runs.
    data, _ = s3.objects[("finsight-floci-backups", uploaded["key"])]
    s3.objects[("finsight-floci-backups", uploaded["key"])] = (data, {"sha256": "bad"})
    with pytest.raises(BackupError, match="checksum mismatch"):
        download_and_restore(
            dsn="postgresql://postgres:postgres@localhost:5432/finsight",
            bucket="finsight-floci-backups",
            key=uploaded["key"],
            s3_client=s3,
            runner=fake_psql,
        )
