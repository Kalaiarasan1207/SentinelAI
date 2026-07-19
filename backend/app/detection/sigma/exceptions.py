"""Exceptions specific to Sigma rule loading, parsing, and evaluation.

Kept local to the sigma package (rather than app.exceptions) since these
are internal parsing/evaluation concerns, not HTTP-facing errors — Module
3's rule management API will decide how (or whether) to translate these
into app-level exceptions when it exposes rule operations over REST.
"""


class SigmaRuleValidationError(Exception):
    """Raised when a Sigma rule file is malformed or missing required fields."""


class SigmaConditionError(Exception):
    """Raised when a rule's `condition` expression cannot be parsed or
    references an undefined selection."""