import hashlib

import pytest

from app.storage.migration import migrate_object


class FakeStore:
    def __init__(self):
        self.items = {}

    def put(self, bucket, path, content, content_type):
        self.items[(bucket, path)] = bytes(content)

    def get(self, bucket, path):
        return self.items[(bucket, path)]


def test_migration_verifies_checksum_and_is_idempotent():
    store = FakeStore()
    content = b"synthetic resume"
    kwargs = dict(bucket="resumes", path="candidate/candidate/resume.txt", content=content, content_type="text/plain", expected_sha256=hashlib.sha256(content).hexdigest(), expected_size=len(content), max_bytes=1024)
    assert migrate_object(store, **kwargs).status == "uploaded_verified"
    assert migrate_object(store, already_uploaded=True, **kwargs).status == "already_verified"


def test_migration_rejects_bad_checksum_and_capacity():
    store = FakeStore()
    with pytest.raises(ValueError, match="checksum"):
        migrate_object(store, bucket="resumes", path="x.txt", content=b"x", content_type="text/plain", expected_sha256="0" * 64, expected_size=1, max_bytes=10)
    with pytest.raises(ValueError, match="capacity"):
        migrate_object(store, bucket="resumes", path="x.txt", content=b"x", content_type="text/plain", expected_sha256=hashlib.sha256(b"x").hexdigest(), expected_size=1, max_bytes=0)
