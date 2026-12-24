from pathlib import Path

from scripts.phase17d_storage_rehearsal import is_private_access_denial, read_env
from app.storage.backend import normalize_signed_url


def test_rehearsal_env_reader_does_not_require_printing_secrets(tmp_path: Path):
    path = tmp_path / ".env"
    path.write_text("SUPABASE_PROJECT_REF=klwxduuedqjeuiilorgm\nSUPABASE_STORAGE_SERVER_KEY=secret\n", encoding="utf-8")
    values = read_env(path)
    assert values["SUPABASE_PROJECT_REF"] == "klwxduuedqjeuiilorgm"
    assert values["SUPABASE_STORAGE_SERVER_KEY"] == "secret"


def test_signed_url_normalization_does_not_duplicate_storage_prefix():
    root = "https://example.supabase.co"
    base = root + "/storage/v1"
    assert normalize_signed_url(root, base, "/storage/v1/object/sign/resumes/x?token=x") == base + "/object/sign/resumes/x?token=x"
    assert normalize_signed_url(root, base, "/object/sign/resumes/x?token=x") == base + "/object/sign/resumes/x?token=x"
    assert normalize_signed_url(root, base, "object/sign/resumes/x?token=x") == base + "/object/sign/resumes/x?token=x"


def test_private_object_denial_statuses_are_non_success():
    assert all(is_private_access_denial(status) for status in (400, 401, 403, 404))
    assert not is_private_access_denial(200)
