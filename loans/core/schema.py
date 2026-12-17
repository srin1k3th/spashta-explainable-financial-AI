"""Load and query the Loans schema (loans/core/schema.json)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.json")


@dataclass(frozen=True)
class Schema:
    raw: dict = field(repr=False)

    @property
    def features(self) -> list[dict]:
        return self.raw["features"]

    @property
    def input_names(self) -> list[str]:
        """The 19 model inputs, in encoding order."""
        return [f["name"] for f in self.features]

    @property
    def groups(self) -> dict[str, list[str]]:
        return self.raw["groups"]

    @property
    def group_of(self) -> dict[str, str]:
        return {f: g for g, fs in self.groups.items() for f in fs}

    @property
    def sensitive(self) -> list[str]:
        return [f["name"] for f in self.features if f.get("sensitive")]

    @property
    def actionable(self) -> list[str]:
        return [f["name"] for f in self.features if f.get("actionable")]

    @property
    def protected(self) -> dict:
        return self.raw["protected"]

    @property
    def constants(self) -> dict:
        return self.raw["constants"]

    @property
    def as_of(self) -> str:
        return self.raw["as_of"]

    def feature(self, name: str) -> dict:
        for f in self.features:
            if f["name"] == name:
                return f
        raise KeyError(name)

    def levels(self, name: str) -> list | None:
        return self.feature(name).get("levels")


@lru_cache(maxsize=1)
def load_schema(path: str | None = None) -> Schema:
    p = Path(path) if path else SCHEMA_PATH
    return Schema(json.loads(p.read_text(encoding="utf-8")))
