"""
Input and 5-Tuple Automaton Validation Module.

Provides strict validation for epsilon-NFA definitions and input test strings
in accordance with CSET302 formal automata specifications.
"""

from typing import Dict, Iterable, List, Set, Tuple

EPSILON_ALIASES = {"ε", "eps", "epsilon", ""}
CANONICAL_EPSILON = "ε"


class AutomatonValidationError(ValueError):
    """Raised when an automaton definition or input string violates formal rules."""


def normalize_symbol(symbol: str) -> str:
    """Normalize epsilon aliases ('eps', 'epsilon', '') to canonical 'ε'.

    Args:
        symbol: Raw transition symbol string.

    Returns:
        Canonical 'ε' if symbol is an epsilon alias, otherwise stripped symbol.
    """
    cleaned = symbol.strip()
    if cleaned.lower() in {"eps", "epsilon"} or cleaned in {"ε", ""}:
        return CANONICAL_EPSILON
    return cleaned


def validate_automaton(
    states: List[str],
    alphabet: List[str],
    transitions: Dict[Tuple[str, str], Set[str]],
    start_state: str,
    final_states: Set[str],
) -> None:
    """Validate the 5-tuple M = (Q, Σ, δ, q0, F) of an epsilon-NFA.

    Args:
        states: Ordered list of state identifiers Q.
        alphabet: List of input alphabet symbols Σ (must not include ε).
        transitions: Mapping (state, symbol) -> set of destination states.
        start_state: Initial state q0.
        final_states: Set of accepting states F.

    Raises:
        AutomatonValidationError: If any formal tuple invariant is violated.
    """
    if not states:
        raise AutomatonValidationError("State set Q cannot be empty.")

    cleaned_states = [s.strip() for s in states]
    if any(not s for s in cleaned_states):
        raise AutomatonValidationError("State identifiers cannot be blank.")
    if len(set(cleaned_states)) != len(cleaned_states):
        raise AutomatonValidationError("Duplicate state identifiers detected in Q.")

    state_set = set(cleaned_states)

    if not alphabet:
        raise AutomatonValidationError("Input alphabet Σ cannot be empty.")

    cleaned_alphabet = [a.strip() for a in alphabet]
    if any(not a for a in cleaned_alphabet):
        raise AutomatonValidationError("Alphabet symbols cannot be blank.")
    if len(set(cleaned_alphabet)) != len(cleaned_alphabet):
        raise AutomatonValidationError("Duplicate symbols detected in alphabet Σ.")

    for sym in cleaned_alphabet:
        if sym == CANONICAL_EPSILON or sym.lower() in {"eps", "epsilon"}:
            raise AutomatonValidationError(
                f"Symbol '{sym}' is reserved for ε-transitions and cannot belong to Σ."
            )

    alphabet_set = set(cleaned_alphabet)

    if not start_state or start_state not in state_set:
        raise AutomatonValidationError(
            f"Start state '{start_state}' must be a valid member of Q = {cleaned_states}."
        )

    invalid_finals = set(final_states) - state_set
    if invalid_finals:
        raise AutomatonValidationError(
            f"Accepting states {sorted(invalid_finals)} are not in Q = {cleaned_states}."
        )

    for (src, sym), targets in transitions.items():
        if src not in state_set:
            raise AutomatonValidationError(
                f"Transition source state '{src}' is not defined in Q."
            )
        if sym != CANONICAL_EPSILON and sym not in alphabet_set:
            raise AutomatonValidationError(
                f"Transition symbol '{sym}' from '{src}' is not in Σ ∪ {{ε}}."
            )
        unknown_targets = set(targets) - state_set
        if unknown_targets:
            raise AutomatonValidationError(
                f"Transition δ({src}, {sym}) references undefined target state(s): {sorted(unknown_targets)}."
            )


def validate_and_tokenize_input(input_string: str, alphabet: Iterable[str]) -> List[str]:
    """Validate an input string against Σ and tokenize it into alphabet symbols.

    Documented Rules:
        - Empty string "" or standalone "ε" represents the empty string ε (0 symbols).
        - If all symbols in Σ are single characters, characters are read sequentially
          (e.g., "aab" -> ["a", "a", "b"]).
        - Multi-character alphabet symbols are supported via whitespace/comma separation.
        - Any symbol not in Σ raises AutomatonValidationError rather than silent rejection.

    Args:
        input_string: Raw string entered by the user.
        alphabet: Valid input alphabet Σ.

    Returns:
        List of validated input tokens from Σ.

    Raises:
        AutomatonValidationError: If any symbol is outside Σ.
    """
    alpha_list = list(alphabet)
    alpha_set = set(alpha_list)
    raw = input_string.strip()

    if raw == "" or raw == CANONICAL_EPSILON:
        return []

    if all(len(sym) == 1 for sym in alpha_list) and "," not in raw and " " not in raw:
        tokens = list(raw)
    else:
        sep = "," if "," in raw else None
        tokens = [tok.strip() for tok in raw.split(sep) if tok.strip()]

    for tok in tokens:
        if tok not in alpha_set:
            raise AutomatonValidationError(
                f"Unknown symbol '{tok}' in input string. Allowed alphabet Σ = {sorted(alpha_list)}."
            )

    return tokens
