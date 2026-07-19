"""SigmaRuleState repository — data access for persisted rule metadata
and enabled/disabled overrides."""
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy.orm import Session

from app.models.sigma_rule_state import SigmaRuleState
from app.repositories.base_repository import BaseRepository


class SigmaRuleRepository(BaseRepository[SigmaRuleState]):
    def __init__(self, db: Session) -> None:
        super().__init__(SigmaRuleState, db)

    def get_by_rule_id(self, rule_id: str) -> Optional[SigmaRuleState]:
        return self.db.query(SigmaRuleState).filter(SigmaRuleState.rule_id == rule_id).first()

    def list_all(self) -> List[SigmaRuleState]:
        return list(self.db.query(SigmaRuleState).order_by(SigmaRuleState.title.asc()).all())

    def upsert(
        self,
        *,
        rule_id: str,
        title: str,
        level: str,
        status: str,
        source_file: str,
        tags: List[Any],
        content_hash: str,
    ) -> SigmaRuleState:
        """
        Create a new persisted rule state, or update an existing one's
        metadata/content_hash/loaded_at — while deliberately preserving
        its existing `enabled` value. This is what makes disabling a
        rule stick across a reload: re-syncing from disk refreshes the
        rule's title/level/hash, but never silently re-enables it.
        """
        existing = self.get_by_rule_id(rule_id)
        now = datetime.now(timezone.utc)

        if existing is None:
            new_state = SigmaRuleState(
                rule_id=rule_id,
                title=title,
                level=level,
                status=status,
                enabled=True,
                source_file=source_file,
                tags=tags,
                content_hash=content_hash,
                loaded_at=now,
            )
            return self.create(new_state)

        existing.title = title
        existing.level = level
        existing.status = status
        existing.source_file = source_file
        existing.tags = tags
        existing.content_hash = content_hash
        existing.loaded_at = now
        self.db.add(existing)
        self.db.commit()
        self.db.refresh(existing)
        return existing

    def set_enabled(self, rule_id: str, enabled: bool) -> Optional[SigmaRuleState]:
        state = self.get_by_rule_id(rule_id)
        if state is None:
            return None
        state.enabled = enabled
        self.db.add(state)
        self.db.commit()
        self.db.refresh(state)
        return state