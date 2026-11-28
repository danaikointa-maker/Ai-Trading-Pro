"""Offline Development Office proposal policy; never grants execution authority.

The VM100 Office owns identity, durable approvals and workers. This shared
contract evaluates a scoped proposal without importing trading/runtime modules.
"""
from __future__ import annotations

import hashlib
import json
from enum import Enum
from pathlib import PurePosixPath
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Disposition(str, Enum):
    autonomous = "autonomous"
    approval_required = "approval_required"
    denied = "denied"


class DevelopmentProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    tenant_id: UUID
    project_id: UUID
    task_id: str = Field(pattern=r"^U(?:0[0-9]|1[0-8])(?:\.[a-z0-9-]+)?$")
    repository: str = Field(pattern=r"^danaikointa-maker/Ai-Trading-Pro$")
    base_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    patch_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    action: str = Field(min_length=1, max_length=80)
    environment: str = Field(min_length=1, max_length=32)
    paths: tuple[str, ...] = Field(default=(), max_length=200)

    @field_validator("paths")
    @classmethod
    def safe_relative_paths(cls, paths: tuple[str, ...]) -> tuple[str, ...]:
        for path in paths:
            if (not path or "\\" in path or ":" in path or path.startswith("/")
                    or any(ord(c) < 32 for c in path)
                    or any(p in {"", ".", ".."} for p in path.split("/"))):
                raise ValueError("paths must be canonical repository-relative paths")
        return tuple(sorted(set(paths)))

    def fingerprint(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode()).hexdigest()


class ProposalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    disposition: Disposition
    reason: str
    proposal_sha256: str
    execution_enabled: Literal[False] = False


_READ_ACTIONS = {"source.read", "tests.run", "diff.review"}
_LOCAL_ACTIONS = {"code.edit", "commit.local"}
_APPROVAL_ACTIONS = {
    "pull_request.merge", "staging.deploy", "production.deploy", "service.restart",
    "database.migrate", "network.change", "identity.change", "dependency.install",
    "model.spend", "external.publish",
}
_SAFE_ROOTS = {"docs", "tests", "apps", "services", "packages", "integrations", "scripts"}
_SENSITIVE_PARTS = {".env", ".ssh", ".git", "secrets", "credentials", "private_keys"}
_REVIEW_PARTS = {"auth", "security", "roles", "policy", "permissions", "approval"}
_REVIEW_PREFIXES = (
    "services/execution_gateway/", "services/risk_engine/", "services/bridge/",
    "integrations/brokers/", "packages/persistence/", "config/", ".github/",
)


def evaluate_development_proposal(proposal: DevelopmentProposal) -> ProposalDecision:
    """Classify only. A worker must independently enforce scope and approved tools.

    Approval never upgrades this contract into a shell/execution capability.
    Unknown operations and non-development scopes fail closed.
    """
    def result(disposition: Disposition, reason: str) -> ProposalDecision:
        return ProposalDecision(disposition=disposition, reason=reason,
                                proposal_sha256=proposal.fingerprint())

    if proposal.environment not in {"isolated_worktree", "test_sandbox", "staging", "production"}:
        return result(Disposition.denied, "unknown_environment")
    for path in proposal.paths:
        parts = PurePosixPath(path).parts
        if any(p.lower() in _SENSITIVE_PARTS or p.lower().startswith(".env.") for p in parts):
            return result(Disposition.denied, "secret_or_control_path")
    known = _READ_ACTIONS | _LOCAL_ACTIONS | _APPROVAL_ACTIONS | {"pull_request.create"}
    if proposal.action not in known:
        return result(Disposition.denied, "unknown_or_forbidden_action")
    if proposal.action in _APPROVAL_ACTIONS or proposal.environment in {"staging", "production"}:
        return result(Disposition.approval_required, "human_review_required")
    if not proposal.paths:
        return result(Disposition.denied, "explicit_file_scope_required")
    for path in proposal.paths:
        parts = PurePosixPath(path).parts
        if parts[0] not in _SAFE_ROOTS:
            return result(Disposition.approval_required, "unclassified_file_scope")
        if (path.startswith(_REVIEW_PREFIXES)
                or any(any(word in p.lower() for word in _REVIEW_PARTS) for p in parts)):
            return result(Disposition.approval_required, "sensitive_code_review_required")
    return result(Disposition.autonomous, "scoped_development_only")
