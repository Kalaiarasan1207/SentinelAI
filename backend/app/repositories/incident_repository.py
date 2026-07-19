"""Incident repository — data access for the Incident entity."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.repositories.base_repository import BaseRepository

_CLOSED_STATUSES = ("resolved", "closed")


class IncidentRepository(BaseRepository[Incident]):
    def __init__(self, db: Session) -> None:
        super().__init__(Incident, db)

    def list_recent(self, skip: int = 0, limit: int = 100) -> List[Incident]:
        return list(
            self.db.query(Incident)
            .order_by(Incident.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[Incident]:
        return list(
            self.db.query(Incident)
            .filter(Incident.status == status)
            .order_by(Incident.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_active(self, skip: int = 0, limit: int = 100) -> List[Incident]:
        """Incidents that aren't resolved/closed yet — the default view
        for an "alerts" feed, which cares about what's still open."""
        return list(
            self.db.query(Incident)
            .filter(~Incident.status.in_(_CLOSED_STATUSES))
            .order_by(Incident.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def count_all(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Incident)) or 0

    def count_by_status(self, status: str) -> int:
        return (
            self.db.query(func.count(Incident.id)).filter(Incident.status == status).scalar() or 0
        )

    def count_active(self) -> int:
        return (
            self.db.query(func.count(Incident.id))
            .filter(~Incident.status.in_(_CLOSED_STATUSES))
            .scalar()
            or 0
        )

    def get_by_detection_id(self, detection_id: str) -> Optional[Incident]:
        """Look up an incident by the detection_id that generated it —
        used to avoid creating duplicate incidents for the same detection."""
        return self.db.query(Incident).filter(Incident.detection_id == detection_id).first()

    def update_status(self, incident: Incident, status: str) -> Incident:
        incident.status = status
        timeline = list(incident.timeline or [])
        timeline.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "status_changed",
                "description": f"Status changed to '{status}'",
            }
        )
        incident.timeline = timeline
        self.db.add(incident)
        self.db.commit()
        self.db.refresh(incident)
        return incident

    def get_statistics(self) -> Dict[str, Any]:
        severity_rows = (
            self.db.query(Incident.severity, func.count(Incident.id))
            .group_by(Incident.severity)
            .all()
        )
        status_rows = (
            self.db.query(Incident.status, func.count(Incident.id)).group_by(Incident.status).all()
        )
        threat_type_rows = (
            self.db.query(Incident.threat_type, func.count(Incident.id))
            .group_by(Incident.threat_type)
            .all()
        )

        return {
            "total_incidents": self.count_all(),
            "by_severity": [{"severity": s, "count": c} for s, c in severity_rows],
            "by_status": [{"status": s, "count": c} for s, c in status_rows],
            "by_threat_type": [{"threat_type": t or "unknown", "count": c} for t, c in threat_type_rows],
        }

    def get_average_response_time_seconds(self) -> Optional[float]:
        """
        Average time (in seconds) between an incident's creation and its
        most recent update, for incidents currently in a closed state
        (resolved/closed/false_positive) — i.e. "how long does it
        typically take from detection to resolution". Computed directly
        from real persisted timestamps (created_at/updated_at), not an
        in-memory estimate, since this reflects genuine incident
        handling time and should survive process restarts.

        Returns None if there are no closed incidents yet, rather than 0,
        to distinguish "no data" from "instantaneous resolution".
        """
        closed_statuses = _CLOSED_STATUSES + ("false_positive",)
        avg_seconds = (
            self.db.query(
                func.avg(func.extract("epoch", Incident.updated_at - Incident.created_at))
            )
            .filter(Incident.status.in_(closed_statuses))
            .scalar()
        )
        return round(float(avg_seconds), 2) if avg_seconds is not None else None