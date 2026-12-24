import io
import urllib.error

from scripts.phase17d_key_rotation_preflight import auth_admin_probe


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b'{"users":[]}'


def test_auth_admin_probe_uses_read_only_success_without_recording_rows(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["method"] = request.method
        captured["url"] = request.full_url
        captured["headers"] = dict(request.headers)
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("scripts.phase17d_key_rotation_preflight.urllib.request.urlopen", fake_urlopen)
    result = auth_admin_probe(
        {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_AUTH_ADMIN_KEY": "synthetic-server-key",
        }
    )

    assert result == {"status": "passed", "http_status": 200, "safe_code": "ok"}
    assert captured["method"] == "GET"
    assert "/auth/v1/admin/users" in captured["url"]
    assert captured["timeout"] == 20


def test_auth_admin_probe_classifies_rejected_key_without_exposing_response(monkeypatch):
    def fake_urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url,
            401,
            "rejected",
            {},
            io.BytesIO(b'{"msg":"secret must not be recorded"}'),
        )

    monkeypatch.setattr("scripts.phase17d_key_rotation_preflight.urllib.request.urlopen", fake_urlopen)
    result = auth_admin_probe(
        {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_AUTH_ADMIN_KEY": "synthetic"}
    )
    assert result["status"] == "failed"
    assert result["http_status"] == 401


def test_auth_admin_probe_requires_local_configuration():
    assert auth_admin_probe({})["safe_code"] == "configuration_missing"


def test_auth_admin_probe_uses_reviewed_project_url_when_url_is_omitted(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse()

    monkeypatch.setattr("scripts.phase17d_key_rotation_preflight.urllib.request.urlopen", fake_urlopen)
    result = auth_admin_probe({"SUPABASE_AUTH_ADMIN_KEY": "synthetic"})
    assert result["status"] == "passed"
    assert captured["url"].startswith("https://webmgxidfqqiviconzhg.supabase.co/auth/v1/admin/users")
