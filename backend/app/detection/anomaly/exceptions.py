"""Exceptions specific to anomaly model training."""


class InsufficientTrainingDataError(Exception):
    """Raised when there aren't enough log entries to train a meaningful
    Isolation Forest model. Training on too few samples produces a model
    that either flags everything or nothing as anomalous."""