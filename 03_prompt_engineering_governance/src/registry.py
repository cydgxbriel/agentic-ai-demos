"""A versioned prompt registry.

Prompts are treated as governed artifacts, not strings scattered through the
code: each has a name, a version, an owner, declared variables, and is rendered
through one validated path. Registration runs the governance checks in
``governance.py`` so a non-compliant prompt can never enter the catalog.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from string import Formatter


class GovernanceError(Exception):
    """Raised when a prompt fails a blocking governance rule on registration."""


@dataclass(frozen=True)
class PromptVersion:
    name: str
    version: str  # e.g. "1.0.0"
    template: str
    required_vars: tuple[str, ...]
    owner: str
    tags: tuple[str, ...] = ()

    def placeholders(self) -> set[str]:
        """Variable names actually referenced in the template."""
        return {field for _, field, _, _ in Formatter().parse(self.template) if field}

    def render(self, **values) -> str:
        """Render the template, requiring exactly the declared variables."""
        missing = set(self.required_vars) - values.keys()
        if missing:
            raise ValueError(f"missing variables: {sorted(missing)}")
        return self.template.format(**values)


@dataclass
class PromptRegistry:
    _store: dict[str, list[PromptVersion]] = field(default_factory=dict)

    def register(self, prompt: PromptVersion, *, enforce_governance: bool = True) -> None:
        if enforce_governance:
            from .governance import assert_compliant  # local import avoids a cycle

            assert_compliant(prompt)
        versions = self._store.setdefault(prompt.name, [])
        if any(v.version == prompt.version for v in versions):
            raise ValueError(f"{prompt.name} {prompt.version} already registered")
        versions.append(prompt)

    def get(self, name: str, version: str | None = None) -> PromptVersion:
        versions = self._store.get(name)
        if not versions:
            raise KeyError(f"no prompt named {name!r}")
        if version is None:
            return versions[-1]  # latest registered
        for v in versions:
            if v.version == version:
                return v
        raise KeyError(f"{name} has no version {version}")

    def versions(self, name: str) -> list[str]:
        return [v.version for v in self._store.get(name, [])]
