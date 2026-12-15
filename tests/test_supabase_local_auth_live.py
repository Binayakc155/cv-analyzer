from scripts.supabase_local_auth_live_verification import sanitize_message


def test_sanitize_message_ignores_empty_values():
    assert sanitize_message("Auth Admin rejected", "", "") == "Auth Admin rejected"


def test_sanitize_message_redacts_non_empty_secret_without_corrupting_text():
    assert sanitize_message("prefix-secret-suffix", "secret") == "prefix-[redacted]-suffix"


def test_sanitize_message_redacts_longest_value_first():
    assert sanitize_message("token=abcdef", "abc", "abcdef") == "token=[redacted]"
