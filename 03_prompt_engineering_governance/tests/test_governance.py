"""Offline tests for prompt governance + registry."""

import pytest

from src.governance import Severity, assert_compliant, lint
from src.registry import GovernanceError, PromptRegistry, PromptVersion


def good_prompt(**overrides) -> PromptVersion:
    base = dict(
        name="p",
        version="1.0.0",
        owner="cyd.goncalves",
        required_vars=("q",),
        template="Answer using only the context; if you don't know, say so. Q: {q}",
    )
    base.update(overrides)
    return PromptVersion(**base)


def test_compliant_prompt_has_no_issues():
    assert lint(good_prompt()) == []


def test_missing_owner_is_error():
    issues = lint(good_prompt(owner="  "))
    assert any(i.rule == "owner_required" and i.severity is Severity.ERROR for i in issues)


def test_vars_mismatch_detected():
    # required_vars claims (q,) but template also uses {name}
    issues = lint(good_prompt(template="Only use context. Hi {name}, Q: {q}", required_vars=("q",)))
    assert any(i.rule == "vars_mismatch" for i in issues)


def test_missing_safety_clause_is_error():
    issues = lint(good_prompt(template="Just answer the question: {q}"))
    assert any(i.rule == "missing_safety_clause" for i in issues)


def test_secret_in_prompt_blocked():
    tmpl = "Only use context. Use api_key=sk-abcdefghij1234567890zzzz. Q: {q}"
    issues = lint(good_prompt(template=tmpl))
    assert any(i.rule == "secret_in_prompt" for i in issues)


def test_render_requires_declared_vars():
    p = good_prompt()
    assert "hello" in p.render(q="hello")
    with pytest.raises(ValueError):
        p.render()  # missing q


def test_registry_rejects_noncompliant_on_register():
    reg = PromptRegistry()
    bad = good_prompt(owner="")
    with pytest.raises(GovernanceError):
        reg.register(bad)


def test_registry_get_latest_and_versioned():
    reg = PromptRegistry()
    reg.register(good_prompt(version="1.0.0"))
    reg.register(good_prompt(version="1.1.0"))
    assert reg.get("p").version == "1.1.0"  # latest
    assert reg.get("p", "1.0.0").version == "1.0.0"
    assert reg.versions("p") == ["1.0.0", "1.1.0"]
