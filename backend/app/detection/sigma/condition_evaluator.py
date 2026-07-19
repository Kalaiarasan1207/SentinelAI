"""Sigma condition expression evaluator.

Sigma's `condition` field is a small boolean expression language, e.g.:
  "selection"
  "selection1 and selection2"
  "selection1 or not selection2"
  "1 of selection_*"
  "all of them"

This is a hand-written recursive-descent parser/interpreter rather than
Python's `eval()` — condition strings can come from rule files that may
not always be fully trusted (e.g. community rule packs), and a custom
interpreter that only ever resolves known selection names to booleans
has no way to execute arbitrary code, unlike `eval`.

Scope note: this covers the common subset of Sigma condition syntax
(and/or/not, parentheses, "N of x", "all of x", "of them"). It does not
implement near/timeframe correlation rules or aggregation conditions
("count() > N"), which are a distinct, more advanced part of the Sigma
spec.
"""
from typing import Dict, List, Optional

from app.detection.sigma.exceptions import SigmaConditionError


def _tokenize(condition: str) -> List[str]:
    spaced = condition.replace("(", " ( ").replace(")", " ) ")
    return [tok for tok in spaced.split() if tok]


def _resolve_selection_pattern(pattern: str, selection_results: Dict[str, bool]) -> List[str]:
    if pattern == "them":
        return list(selection_results.keys())
    if pattern.endswith("*"):
        prefix = pattern[:-1]
        return [name for name in selection_results if name.startswith(prefix)]
    return [pattern] if pattern in selection_results else []


def evaluate_condition(condition: str, selection_results: Dict[str, bool]) -> bool:
    """
    Evaluate a Sigma condition string against a dict mapping each named
    selection to whether it matched (True/False). Returns the overall
    boolean result of the rule's condition.

    Raises SigmaConditionError for empty/malformed conditions or
    references to selection names that don't exist in
    `selection_results` — this is treated as a rule authoring error, not
    something to silently ignore.
    """
    tokens = _tokenize(condition)
    if not tokens:
        raise SigmaConditionError("Condition string is empty")

    position = [0]

    def peek() -> Optional[str]:
        return tokens[position[0]] if position[0] < len(tokens) else None

    def peek_next() -> Optional[str]:
        return tokens[position[0] + 1] if position[0] + 1 < len(tokens) else None

    def advance() -> str:
        tok = tokens[position[0]]
        position[0] += 1
        return tok

    def parse_or() -> bool:
        result = parse_and()
        while peek() == "or":
            advance()
            rhs = parse_and()
            result = result or rhs
        return result

    def parse_and() -> bool:
        result = parse_not()
        while peek() == "and":
            advance()
            rhs = parse_not()
            result = result and rhs
        return result

    def parse_not() -> bool:
        if peek() == "not":
            advance()
            return not parse_not()
        return parse_atom()

    def parse_atom() -> bool:
        tok = peek()
        if tok is None:
            raise SigmaConditionError(f"Unexpected end of condition: {condition!r}")

        if tok == "(":
            advance()
            result = parse_or()
            if peek() != ")":
                raise SigmaConditionError(f"Missing closing ')' in condition: {condition!r}")
            advance()
            return result

        if tok == "all" and peek_next() == "of":
            advance()
            advance()
            pattern_tok = advance()
            names = _resolve_selection_pattern(pattern_tok, selection_results)
            if not names:
                raise SigmaConditionError(
                    f"'all of {pattern_tok}' matched no known selections in condition: {condition!r}"
                )
            return all(selection_results[name] for name in names)

        if tok.isdigit() and peek_next() == "of":
            count_needed = int(advance())
            advance()  # consume "of"
            pattern_tok = advance()
            names = _resolve_selection_pattern(pattern_tok, selection_results)
            if not names:
                raise SigmaConditionError(
                    f"'{count_needed} of {pattern_tok}' matched no known selections in condition: {condition!r}"
                )
            matched_count = sum(1 for name in names if selection_results[name])
            return matched_count >= count_needed

        advance()
        if tok not in selection_results:
            raise SigmaConditionError(
                f"Condition references unknown selection '{tok}': {condition!r}"
            )
        return selection_results[tok]

    result = parse_or()
    if position[0] != len(tokens):
        raise SigmaConditionError(f"Unexpected trailing tokens in condition: {condition!r}")
    return result