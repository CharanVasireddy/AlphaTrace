"""Markdown knowledge ingestion for heuristics, rules, constraints, and teaching text."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class EvalRule:
    """A conditional scoring rule sourced from the markdown knowledge base."""

    feature: str
    operator: str
    threshold: int
    action: str
    delta: int
    source_line: str

    def applies_to(self, feature_value: int) -> bool:
        operators = {
            ">": lambda left, right: left > right,
            "<": lambda left, right: left < right,
            ">=": lambda left, right: left >= right,
            "<=": lambda left, right: left <= right,
            "==": lambda left, right: left == right,
            "!=": lambda left, right: left != right,
        }
        return operators.get(self.operator, lambda *_: False)(feature_value, self.threshold)

    def apply(self, feature_value: int) -> int:
        if not self.applies_to(feature_value):
            return 0
        return self.delta if self.action == "+=" else -self.delta

    def as_text(self) -> str:
        return (
            f"If `{self.feature}` {self.operator} {self.threshold}, "
            f"then score {self.action} {self.delta}."
        )


@dataclass(slots=True)
class RuleApplication:
    """A concrete rule application for the current state."""

    rule: EvalRule
    feature_value: int
    delta: int
    active: bool


@dataclass(slots=True)
class KnowledgeDocument:
    """Parsed markdown content plus structured sections used by the app."""

    raw_markdown: str
    heuristics: dict[str, int] = field(default_factory=dict)
    evaluation_rules: list[EvalRule] = field(default_factory=list)
    constraints: dict[str, str] = field(default_factory=dict)
    fallback: dict[str, str] = field(default_factory=dict)
    sections: dict[str, list[str]] = field(default_factory=dict)


class KnowledgeLoader:
    """Loads a markdown knowledge file and exposes structured search guidance."""

    _SECTION = re.compile(r"^##\s+(.+?)\s*$")
    _KV = re.compile(r"^-\s*([\w_]+):\s*(-?\d+)\s*$")
    _KV_TEXT = re.compile(r"^-\s*([\w_]+):\s*(.+?)\s*$")
    _RULE = re.compile(
        r"^-\s*if\s+([\w_]+)\s*([<>=!]+)\s*(-?\d+)\s+then\s+score\s*([+\-]=)\s*(-?\d+)\s*$",
        re.IGNORECASE,
    )

    def __init__(self) -> None:
        self.document = KnowledgeDocument(raw_markdown="")

    @property
    def heuristics(self) -> dict[str, int]:
        return self.document.heuristics

    @property
    def evaluation_rules(self) -> list[EvalRule]:
        return self.document.evaluation_rules

    @property
    def constraints(self) -> dict[str, str]:
        return self.document.constraints

    def load(self, md_path: str) -> KnowledgeDocument:
        path = Path(md_path)
        raw_markdown = path.read_text(encoding="utf-8")
        sections: dict[str, list[str]] = {}
        current_section = "overview"
        sections[current_section] = []

        heuristics: dict[str, int] = {}
        evaluation_rules: list[EvalRule] = []
        constraints: dict[str, str] = {}
        fallback: dict[str, str] = {}

        for raw_line in raw_markdown.splitlines():
            stripped = raw_line.strip()
            section_match = self._SECTION.match(stripped)
            if section_match:
                current_section = self._normalize_section_name(section_match.group(1))
                sections.setdefault(current_section, [])
                continue

            if stripped:
                sections.setdefault(current_section, []).append(raw_line.rstrip())

            if current_section == "heuristics":
                kv_match = self._KV.match(stripped)
                if kv_match:
                    heuristics[kv_match.group(1)] = int(kv_match.group(2))
            elif current_section == "evaluation_rules":
                rule_match = self._RULE.match(stripped)
                if rule_match:
                    evaluation_rules.append(
                        EvalRule(
                            feature=rule_match.group(1),
                            operator=rule_match.group(2),
                            threshold=int(rule_match.group(3)),
                            action=rule_match.group(4),
                            delta=int(rule_match.group(5)),
                            source_line=stripped,
                        )
                    )
            elif current_section == "constraints":
                kv_text_match = self._KV_TEXT.match(stripped)
                if kv_text_match:
                    constraints[kv_text_match.group(1)] = kv_text_match.group(2)
            elif current_section == "fallback":
                kv_text_match = self._KV_TEXT.match(stripped)
                if kv_text_match:
                    fallback[kv_text_match.group(1)] = kv_text_match.group(2)

        self.document = KnowledgeDocument(
            raw_markdown=raw_markdown,
            heuristics=heuristics,
            evaluation_rules=evaluation_rules,
            constraints=self._apply_constraint_defaults(constraints, fallback),
            fallback=fallback,
            sections=sections,
        )
        return self.document

    def get_heuristic(self, key: str, default: int = 0) -> int:
        return int(self.document.heuristics.get(key, default))

    def get_constraint_int(self, key: str, default: int) -> int:
        value = self.document.constraints.get(key)
        if value is None:
            return default
        try:
            return int(value)
        except ValueError:
            return default

    def get_constraint_float(self, key: str, default: float) -> float:
        value = self.document.constraints.get(key)
        if value is None:
            return default
        try:
            return float(value)
        except ValueError:
            return default

    def list_tooltips(self) -> list[dict[str, str]]:
        heuristics = [
            {"type": "heuristic", "label": key, "description": f"Weight {value:+d}"}
            for key, value in self.document.heuristics.items()
        ]
        rules = [
            {"type": "rule", "label": rule.feature, "description": rule.as_text()}
            for rule in self.document.evaluation_rules
        ]
        return heuristics + rules

    def explain_active_rules(self, features: dict[str, int]) -> list[RuleApplication]:
        applications: list[RuleApplication] = []
        for rule in self.document.evaluation_rules:
            feature_value = features.get(rule.feature, 0)
            delta = rule.apply(feature_value)
            applications.append(
                RuleApplication(
                    rule=rule,
                    feature_value=feature_value,
                    delta=delta,
                    active=delta != 0,
                )
            )
        return applications

    def _apply_constraint_defaults(
        self,
        constraints: dict[str, str],
        fallback: dict[str, str],
    ) -> dict[str, str]:
        merged = dict(constraints)
        defaults = {
            "max_depth": "6",
            "min_depth": "1",
            "time_limit_ms": "2500",
            "visual_tree_depth": "4",
            "explanation_detail": "standard",
        }
        for key, default in defaults.items():
            merged.setdefault(key, fallback.get(key, default))
        return merged

    def _normalize_section_name(self, value: str) -> str:
        return value.strip().lower().replace(" ", "_")
