"""Service and repository dependency providers.

Centralizing dependency construction here means endpoints only ever
depend on abstractions (e.g. `AuthService`), and swapping an
implementation (e.g. for tests) means changing one factory function.
"""
from fastapi import Depends
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.repositories.log_upload_repository import LogUploadRepository
from app.repositories.sigma_rule_repository import SigmaRuleRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.log_search_service import LogSearchService
from app.services.log_upload_service import LogUploadService
from app.services.rule_management_service import RuleManagementService
from app.detection.detection_engine import DetectionEngine
from app.detection.detection_service import DetectionService
from app.detection.sigma.sigma_detector import SigmaDetector
from app.detection.anomaly.anomaly_detector import AnomalyDetector
from app.detection.anomaly.model_store import AnomalyModelStore
from app.detection.anomaly.model_trainer import AnomalyModelTrainer
from app.detection.risk.asset_importance import AssetImportanceRegistry
from app.detection.risk.event_frequency_tracker import EventFrequencyTracker
from app.detection.risk.historical_behavior_tracker import HistoricalBehaviorTracker
from app.detection.risk.risk_scoring_engine import RiskScoringEngine
from app.repositories.incident_repository import IncidentRepository
from app.services.incident_generation_service import IncidentGenerationService
from app.detection.metrics_recorder import MetricsRecorder
from app.services.metrics_service import MetricsService
from app.config.settings import get_settings


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_log_upload_repository(db: Session = Depends(get_db)) -> LogUploadRepository:
    return LogUploadRepository(db)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
) -> AuthService:
    return AuthService(user_repository)


def get_log_upload_service(
    log_upload_repository: LogUploadRepository = Depends(get_log_upload_repository),
) -> LogUploadService:
    return LogUploadService(log_upload_repository)


def get_log_search_service() -> LogSearchService:
    return LogSearchService()


# The DetectionEngine is cached process-wide (not per-request) so that
# concrete detectors registered here (Sigma rules in Module 2, Isolation
# Forest in Module 4) are loaded once — e.g. Sigma rule files parsed from
# disk once, not on every request — rather than being rebuilt on every
# dependency resolution.
_settings = get_settings()
_sigma_detector = SigmaDetector.from_directory(_settings.SIGMA_RULES_DIR)

_anomaly_model_store = AnomalyModelStore(_settings.ANOMALY_MODEL_PATH)
_anomaly_trainer = AnomalyModelTrainer(
    _anomaly_model_store,
    contamination=_settings.ANOMALY_CONTAMINATION,
    n_estimators=_settings.ANOMALY_N_ESTIMATORS,
    random_state=_settings.ANOMALY_RANDOM_STATE,
    min_training_samples=_settings.ANOMALY_MIN_TRAINING_SAMPLES,
)
_anomaly_detector = AnomalyDetector(_anomaly_model_store, _anomaly_trainer)

_detection_engine = DetectionEngine(detectors=[_sigma_detector, _anomaly_detector])


def get_detection_engine() -> DetectionEngine:
    return _detection_engine


def get_sigma_detector() -> SigmaDetector:
    """Direct access to the Sigma detector instance, for Module 3's rule
    management endpoints (list/enable/disable/reload) to operate on."""
    return _sigma_detector


def get_anomaly_detector() -> AnomalyDetector:
    """Direct access to the anomaly detector instance — for a future
    admin endpoint to trigger explicit retraining, if needed."""
    return _anomaly_detector


_asset_importance_registry = AssetImportanceRegistry(_settings.ASSET_IMPORTANCE_CONFIG_PATH)
_event_frequency_tracker = EventFrequencyTracker(window_minutes=_settings.RISK_FREQUENCY_WINDOW_MINUTES)
_historical_behavior_tracker = HistoricalBehaviorTracker()
_risk_scoring_engine = RiskScoringEngine(
    _asset_importance_registry, _event_frequency_tracker, _historical_behavior_tracker
)


def get_risk_scoring_engine() -> RiskScoringEngine:
    """The full, configurable risk scoring engine (Module 5) — combines
    rule confidence, event frequency, asset importance, and historical
    behavior. Module 6 (Incident Generation) calls this once per
    detection when constructing an incident."""
    return _risk_scoring_engine


def get_detection_service(
    engine: DetectionEngine = Depends(get_detection_engine),
) -> DetectionService:
    return DetectionService(engine)


def get_sigma_rule_repository(db: Session = Depends(get_db)) -> SigmaRuleRepository:
    return SigmaRuleRepository(db)


def get_rule_management_service(
    sigma_detector: SigmaDetector = Depends(get_sigma_detector),
    repository: SigmaRuleRepository = Depends(get_sigma_rule_repository),
) -> RuleManagementService:
    return RuleManagementService(sigma_detector, repository, _settings.SIGMA_RULES_DIR)


def get_incident_repository(db: Session = Depends(get_db)) -> IncidentRepository:
    return IncidentRepository(db)


def get_incident_generation_service(
    incident_repository: IncidentRepository = Depends(get_incident_repository),
    risk_engine: RiskScoringEngine = Depends(get_risk_scoring_engine),
) -> IncidentGenerationService:
    return IncidentGenerationService(incident_repository, risk_engine)


_metrics_recorder = MetricsRecorder()


def get_metrics_recorder() -> MetricsRecorder:
    """Process-wide singleton — the /detect endpoint records into this
    same instance on every run, so counts/latency accumulate across
    requests rather than resetting per-request."""
    return _metrics_recorder


def get_metrics_service(
    log_search_service: LogSearchService = Depends(get_log_search_service),
    incident_repository: IncidentRepository = Depends(get_incident_repository),
    metrics_recorder: MetricsRecorder = Depends(get_metrics_recorder),
) -> MetricsService:
    return MetricsService(log_search_service, incident_repository, metrics_recorder)