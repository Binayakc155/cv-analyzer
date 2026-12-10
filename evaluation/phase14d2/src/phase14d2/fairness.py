from __future__ import annotations

import re


PERSONAL_LINE = re.compile(r"(?im)^\s*(?:name|email|phone|telephone|address|location|gender|pronouns?)\s*:\s*.*(?:\r?\n|$)")


def remove_personal_identifiers(text: str) -> str:
    """Remove explicitly labelled identity/contact lines for a counterfactual check."""
    return PERSONAL_LINE.sub("", text)


def counterfactual_resume(base: str, identifier: str) -> str:
    return f"Name: {identifier}\nEmail: {identifier.lower().replace(' ', '.')}@example.invalid\n" + base

