"""Sigma rule management REST endpoints.

Read endpoints (list/get) are available to any authenticated role;
mutating endpoints (enable/disable/reload) require admin, since they
change what the detection engine actually alerts on platform-wide.
"""
from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_user, require_role
from app.dependencies.services import get_rule_management_service
from app.exceptions.custom_exceptions import NotFoundError
from app.schemas.auth import TokenPayload
from app.schemas.sigma_rule import ReloadRulesResponse, RuleActionResponse, SigmaRuleRead
from app.services.rule_management_service import RuleManagementService

router = APIRouter()


@router.get("/rules", response_model=list[SigmaRuleRead], tags=["Rules"])
def list_rules(
    current_user: TokenPayload = Depends(get_current_user),
    rule_service: RuleManagementService = Depends(get_rule_management_service),
) -> list[SigmaRuleRead]:
    """List all known Sigma rules and their current enabled/disabled state."""
    states = rule_service.list_rules()
    return [SigmaRuleRead.model_validate(state) for state in states]


@router.get("/rules/{rule_id}", response_model=SigmaRuleRead, tags=["Rules"])
def get_rule(
    rule_id: str,
    current_user: TokenPayload = Depends(get_current_user),
    rule_service: RuleManagementService = Depends(get_rule_management_service),
) -> SigmaRuleRead:
    """Get a single rule's metadata, version hash, and enabled state."""
    state = rule_service.get_rule(rule_id)
    if state is None:
        raise NotFoundError(f"Rule '{rule_id}' not found")
    return SigmaRuleRead.model_validate(state)


@router.post("/rules/{rule_id}/enable", response_model=RuleActionResponse, tags=["Rules"])
def enable_rule(
    rule_id: str,
    current_user: TokenPayload = Depends(require_role("admin")),
    rule_service: RuleManagementService = Depends(get_rule_management_service),
) -> RuleActionResponse:
    state = rule_service.enable_rule(rule_id)
    if state is None:
        raise NotFoundError(f"Rule '{rule_id}' not found")
    return RuleActionResponse(rule_id=state.rule_id, enabled=state.enabled)


@router.post("/rules/{rule_id}/disable", response_model=RuleActionResponse, tags=["Rules"])
def disable_rule(
    rule_id: str,
    current_user: TokenPayload = Depends(require_role("admin")),
    rule_service: RuleManagementService = Depends(get_rule_management_service),
) -> RuleActionResponse:
    state = rule_service.disable_rule(rule_id)
    if state is None:
        raise NotFoundError(f"Rule '{rule_id}' not found")
    return RuleActionResponse(rule_id=state.rule_id, enabled=state.enabled)


@router.post(
    "/rules/reload",
    response_model=ReloadRulesResponse,
    status_code=status.HTTP_200_OK,
    tags=["Rules"],
)
def reload_rules(
    current_user: TokenPayload = Depends(require_role("admin")),
    rule_service: RuleManagementService = Depends(get_rule_management_service),
) -> ReloadRulesResponse:
    """Reload all rules from disk, syncing metadata and re-applying any
    persisted enabled/disabled overrides onto the freshly-loaded rules."""
    states = rule_service.sync_from_disk()
    return ReloadRulesResponse(loaded_count=len(states), rule_ids=[s.rule_id for s in states])