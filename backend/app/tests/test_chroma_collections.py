"""Unit tests for ChromaDB collection naming — pure logic, no ChromaDB
connection required."""
from app.rag.collection_definitions import (
    ALL_COLLECTION_TYPES,
    KnowledgeCollectionType,
    collection_name,
)


def test_all_four_collection_types_defined():
    assert len(ALL_COLLECTION_TYPES) == 4
    assert KnowledgeCollectionType.MITRE_ATTACK in ALL_COLLECTION_TYPES
    assert KnowledgeCollectionType.SIGMA_RULES in ALL_COLLECTION_TYPES
    assert KnowledgeCollectionType.CISA_ADVISORIES in ALL_COLLECTION_TYPES
    assert KnowledgeCollectionType.NVD_CVE in ALL_COLLECTION_TYPES


def test_collection_name_uses_configured_prefix():
    name = collection_name(KnowledgeCollectionType.MITRE_ATTACK)
    assert name.endswith("mitre_attack")
    assert "-" in name


def test_all_collection_names_are_unique():
    names = [collection_name(t) for t in ALL_COLLECTION_TYPES]
    assert len(names) == len(set(names))