"""Pydantic schemas for Sigma rule management endpoints."""
from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict


class SigmaRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_id: str
    title: str
    level: str
    status: str
    enabled: bool
    source_file: str
    tags: List[str] = []
    content_hash: str
    loaded_at: datetime


class RuleActionResponse(BaseModel):
    rule_id: str
    enabled: bool


class ReloadRulesResponse(BaseModel):
    loaded_count: int
    rule_ids: List[str]