"""ChromaDB knowledge collection definitions.

Mirrors the pattern from Sprint 2's OpenSearch index definitions
(app.search.index_definitions): a small enum of known collection types
plus a naming helper, so collection names are computed consistently
everywhere rather than hardcoded as string literals throughout the codebase.

Per Sprint 0's Section 20 design, four knowledge sources are collected:
MITRE ATT&CK (techniques/tactics), Sigma Rules (detection metadata),
CISA Advisories (published bulletins), and NVD CVE (vulnerability records).
"""
from enum import Enum

from app.config.settings import get_settings

settings = get_settings()


class KnowledgeCollectionType(str, Enum):
    MITRE_ATTACK = "mitre_attack"
    SIGMA_RULES = "sigma_rules"
    CISA_ADVISORIES = "cisa_advisories"
    NVD_CVE = "nvd_cve"


ALL_COLLECTION_TYPES = [
    KnowledgeCollectionType.MITRE_ATTACK,
    KnowledgeCollectionType.SIGMA_RULES,
    KnowledgeCollectionType.CISA_ADVISORIES,
    KnowledgeCollectionType.NVD_CVE,
]


def collection_name(collection_type: KnowledgeCollectionType) -> str:
    """Build the fully-qualified collection name, e.g. 'sentinelai-mitre_attack'."""
    return f"{settings.CHROMADB_COLLECTION_PREFIX}-{collection_type.value}"