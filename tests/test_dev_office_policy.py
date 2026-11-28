from uuid import UUID

import pytest
from pydantic import ValidationError

from packages.shared_schemas.dev_office import (
    DevelopmentProposal,
    evaluate_development_proposal,
)


def proposal(**changes):
    values = dict(tenant_id=UUID(int=1), project_id=UUID(int=2), task_id="U12.office",
                  repository="danaikointa-maker/Ai-Trading-Pro", base_sha="a" * 40,
                  patch_sha256="b" * 64, action="code.edit", environment="isolated_worktree",
                  paths=("docs/guide.md",))
    return DevelopmentProposal(**(values | changes))


def test_scoped_development_is_autonomous_but_not_executable():
    decision = evaluate_development_proposal(proposal())
    assert decision.disposition == "autonomous"
    assert decision.execution_enabled is False


@pytest.mark.parametrize("action", ["pull_request.merge", "staging.deploy", "production.deploy",
                                   "service.restart", "database.migrate", "network.change",
                                   "identity.change", "dependency.install", "model.spend"])
def test_elevated_actions_require_approval(action):
    assert evaluate_development_proposal(proposal(action=action)).disposition == "approval_required"


@pytest.mark.parametrize("path", [".env", "docs/.env.local", ".ssh/id_ed25519", ".git/config",
                                 "docs/secrets/key"])
def test_secret_and_control_paths_are_denied(path):
    assert evaluate_development_proposal(proposal(paths=(path,))).disposition == "denied"


@pytest.mark.parametrize("path", ["../secret", "docs/../secret", "C:/secret", "docs\\x",
                                 "/etc/passwd", "docs//x", "docs/./x"])
def test_escaping_paths_are_rejected(path):
    with pytest.raises(ValidationError):
        proposal(paths=(path,))


@pytest.mark.parametrize("action", ["shell.exec", "trading.live", "trading.demo", "secrets.read",
                                   "permission.grant", "worker.unknown"])
def test_unknown_and_trading_actions_are_denied(action):
    assert evaluate_development_proposal(proposal(action=action)).disposition == "denied"


@pytest.mark.parametrize("path", ["services/execution_gateway/gateway.py", "services/risk_engine/manager.py",
                                 "services/api_gateway/auth.py", "config/risk.yaml",
                                 "packages/persistence/db.py", ".github/workflows/ci.yml"])
def test_sensitive_code_requires_review(path):
    assert evaluate_development_proposal(proposal(paths=(path,))).disposition == "approval_required"


def test_every_proposal_scope_change_invalidates_fingerprint():
    original = proposal()
    for change in (dict(tenant_id=UUID(int=3)), dict(project_id=UUID(int=4)),
                   dict(base_sha="c" * 40), dict(patch_sha256="d" * 64),
                   dict(action="source.read"), dict(paths=("docs/other.md",)),
                   dict(environment="staging")):
        assert proposal(**change).fingerprint() != original.fingerprint()


def test_unknown_environment_empty_scope_and_extra_authority_fail_closed():
    assert evaluate_development_proposal(proposal(environment="demo")).disposition == "denied"
    assert evaluate_development_proposal(proposal(paths=())).disposition == "denied"
    with pytest.raises(ValidationError):
        proposal(approved=True)
