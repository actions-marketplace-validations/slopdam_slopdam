# SPDX-License-Identifier: Apache-2.0
import pytest

from slopdam import cli, fixer


@pytest.fixture(autouse=True)
def every_fix_is_verified(monkeypatch, request):
    """Every fix any test makes must change nothing but the text inside string literals."""
    original = fixer.fix_source

    def checked(source, *args, **kwargs):
        new, edits = original(source, *args, **kwargs)
        reason = fixer.verify_fix(source, new)
        assert reason is None, f"{reason}\n--- before\n{source}\n--- after\n{new}"
        return new, edits

    monkeypatch.setattr(fixer, "fix_source", checked)
    monkeypatch.setattr(cli, "fix_source", checked)
    if getattr(request.module, "fix_source", None) is original:  # imported by name
        monkeypatch.setattr(request.module, "fix_source", checked)
