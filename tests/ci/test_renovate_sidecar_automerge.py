"""Which Docker image updates Renovate may merge on its own.

Base image bumps wait for a person, except the sidecars: autoheal and phpmyadmin (no data, no
listener) and digest or patch moves of nginx. Renovate applies packageRules in order and a later
rule wins, so the automerge rules must come after the rule that labels every Docker update.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _rules() -> list[dict]:
    config = json.loads((REPO_ROOT / "renovate.json").read_text(encoding="utf-8"))
    return config["packageRules"]


def _automerge_rules_for(package: str) -> list[tuple[int, dict]]:
    return [
        (index, rule)
        for index, rule in enumerate(_rules())
        if rule.get("automerge") and package in rule.get("matchPackageNames", [])
    ]


def test_sidecars_automerge_without_majors() -> None:
    for package in ["willfarrell/autoheal", "phpmyadmin"]:
        rules = _automerge_rules_for(package)
        assert len(rules) == 1, package
        update_types = rules[0][1]["matchUpdateTypes"]
        assert "digest" in update_types
        assert "major" not in update_types


def test_nginx_automerges_digest_and_patch_only() -> None:
    rules = _automerge_rules_for("nginx")
    assert len(rules) == 1
    assert set(rules[0][1]["matchUpdateTypes"]) == {"digest", "pinDigest", "patch"}


def test_automerge_rules_come_after_the_docker_label_rule() -> None:
    label_rule = next(
        index
        for index, rule in enumerate(_rules())
        if "docker" in rule.get("labels", []) and "matchPackageNames" not in rule
    )
    for package in ["willfarrell/autoheal", "phpmyadmin", "nginx"]:
        for index, _ in _automerge_rules_for(package):
            assert index > label_rule, package


def test_no_other_docker_image_automerges() -> None:
    allowed = {"willfarrell/autoheal", "phpmyadmin", "nginx"}
    for rule in _rules():
        managers = set(rule.get("matchManagers", []))
        if rule.get("automerge") and managers & {"dockerfile", "docker-compose"}:
            assert set(rule["matchPackageNames"]) <= allowed, rule["matchPackageNames"]
