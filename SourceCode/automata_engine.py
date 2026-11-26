"""
Core Automata Theory Engine: ε-NFA to DFA Conversion & Dual String Simulation.

Implements:
1. Iterative DFS ε-closure computation (cycle-safe via visited set).
2. Subset Construction (Powerset Construction) with step-by-step trace logging.
3. Explicit trap/dead state (D_dead = ∅) generation for complete DFAs.
4. Parallel simulation on both the original ε-NFA and converted DFA to verify L(M) = L(M').
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Set, Tuple

from validator import (
    CANONICAL_EPSILON,
    validate_and_tokenize_input,
    validate_automaton,
)


@dataclass
class EpsilonNFA:
    """Formal 5-tuple representation of an ε-NFA: M = (Q, Σ, δ, q0, F)."""

    states: List[str]
    alphabet: List[str]
    transitions: Dict[Tuple[str, str], Set[str]]
    start_state: str
    final_states: Set[str]

    def __post_init__(self) -> None:
        validate_automaton(
            self.states,
            self.alphabet,
            self.transitions,
            self.start_state,
            self.final_states,
        )


@dataclass
class ConversionStep:
    """Audit record for a single Subset Construction transition step."""

    step_num: int
    current_label: str
    current_subset: Tuple[str, ...]
    symbol: str
    move_set: Tuple[str, ...]
    closure_set: Tuple[str, ...]
    target_label: str
    is_new_state: bool


@dataclass
class DFA:
    """Formal 5-tuple representation of the converted DFA: M' = (Q', Σ, δ', q0', F')."""

    states: List[str]
    alphabet: List[str]
    transitions: Dict[Tuple[str, str], str]
    start_state: str
    final_states: Set[str]
    state_mapping: Dict[str, Tuple[str, ...]]
    epsilon_closures: Dict[str, Tuple[str, ...]]
    conversion_steps: List[ConversionStep] = field(default_factory=list)
    has_trap_state: bool = False


def _ordered_subset(states_set: Iterable[str], reference_order: List[str]) -> Tuple[str, ...]:
    """Sort a subset of states deterministically using the input automaton's state order."""
    order_index = {state: idx for idx, state in enumerate(reference_order)}
    return tuple(sorted(set(states_set), key=lambda s: (order_index.get(s, 10**9), s)))


def compute_epsilon_closure(
    states_subset: Iterable[str],
    transitions: Dict[Tuple[str, str], Set[str]],
) -> FrozenSet[str]:
    """Compute ε-closure(T) for a set of states T.

    Algorithmic Assumption:
        Uses an explicit stack and 'visited' set so ε-cycles (e.g., q0 -ε-> q1 -ε-> q0)
        terminate in O(|Q| + |E_ε|) time without infinite recursion.

    Args:
        states_subset: Initial collection of states T.
        transitions: ε-NFA transition map δ.

    Returns:
        FrozenSet of all states reachable from T using zero or more ε-transitions.
    """
    closure: Set[str] = set(states_subset)
    stack: List[str] = list(closure)

    while stack:
        current = stack.pop()
        for next_state in transitions.get((current, CANONICAL_EPSILON), set()):
            if next_state not in closure:
                closure.add(next_state)
                stack.append(next_state)

    return frozenset(closure)


def compute_all_epsilon_closures(enfa: EpsilonNFA) -> Dict[str, Tuple[str, ...]]:
    """Compute ε-closure({q}) for every individual state q ∈ Q."""
    return {
        state: _ordered_subset(
            compute_epsilon_closure({state}, enfa.transitions),
            enfa.states,
        )
        for state in enfa.states
    }


def move(
    states_subset: Iterable[str],
    symbol: str,
    transitions: Dict[Tuple[str, str], Set[str]],
) -> FrozenSet[str]:
    """Compute move(T, a) = ⋃_{q ∈ T} δ(q, a) for a non-epsilon symbol a ∈ Σ."""
    reachable: Set[str] = set()
    for state in states_subset:
        reachable.update(transitions.get((state, symbol), set()))
    return frozenset(reachable)


def convert_enfa_to_dfa(
    enfa: EpsilonNFA,
    explicit_trap_state: bool = True,
) -> DFA:
    """Convert an ε-NFA into an equivalent DFA using Subset Construction.

    Documented Rules for Incomplete Transitions:
        - When move(S, a) = ∅, ε-closure(∅) = ∅.
        - If explicit_trap_state is True (default), an explicit dead/trap state 'D_dead'
          representing ∅ is created with self-loops on all symbols a ∈ Σ, ensuring δ'
          is a total function.
        - If explicit_trap_state is False, transitions leading to ∅ are omitted.

    Args:
        enfa: Validated EpsilonNFA instance.
        explicit_trap_state: Whether to materialize ∅ as an explicit trap state.

    Returns:
        DFA instance containing states, transitions, state subset mappings,
        per-state ε-closures, and step-by-step construction logs.
    """
    all_closures = compute_all_epsilon_closures(enfa)

    start_closure = compute_epsilon_closure({enfa.start_state}, enfa.transitions)
    queue: deque[FrozenSet[str]] = deque([start_closure])

    subset_to_label: Dict[FrozenSet[str], str] = {start_closure: "D0"}
    label_to_subset: Dict[str, Tuple[str, ...]] = {
        "D0": _ordered_subset(start_closure, enfa.states)
    }
    dfa_transitions: Dict[Tuple[str, str], str] = {}
    dfa_final_states: Set[str] = set()
    steps: List[ConversionStep] = []
    next_id = 1
    has_trap = False

    while queue:
        current_subset = queue.popleft()
        current_label = subset_to_label[current_subset]

        if current_subset & enfa.final_states:
            dfa_final_states.add(current_label)

        for symbol in enfa.alphabet:
            moved = move(current_subset, symbol, enfa.transitions)
            next_closure = compute_epsilon_closure(moved, enfa.transitions)

            if not next_closure and not explicit_trap_state:
                steps.append(
                    ConversionStep(
                        step_num=len(steps) + 1,
                        current_label=current_label,
                        current_subset=_ordered_subset(current_subset, enfa.states),
                        symbol=symbol,
                        move_set=(),
                        closure_set=(),
                        target_label="∅ (Undefined)",
                        is_new_state=False,
                    )
                )
                continue

            is_new = False
            if next_closure not in subset_to_label:
                is_new = True
                if not next_closure:
                    new_label = "D_dead"
                    has_trap = True
                else:
                    new_label = f"D{next_id}"
                    next_id += 1
                subset_to_label[next_closure] = new_label
                label_to_subset[new_label] = _ordered_subset(next_closure, enfa.states)
                queue.append(next_closure)

            target_label = subset_to_label[next_closure]
            dfa_transitions[(current_label, symbol)] = target_label

            steps.append(
                ConversionStep(
                    step_num=len(steps) + 1,
                    current_label=current_label,
                    current_subset=_ordered_subset(current_subset, enfa.states),
                    symbol=symbol,
                    move_set=_ordered_subset(moved, enfa.states),
                    closure_set=_ordered_subset(next_closure, enfa.states),
                    target_label=target_label,
                    is_new_state=is_new,
                )
            )

    ordered_dfa_states = list(label_to_subset.keys())
    return DFA(
        states=ordered_dfa_states,
        alphabet=list(enfa.alphabet),
        transitions=dfa_transitions,
        start_state="D0",
        final_states=dfa_final_states,
        state_mapping=label_to_subset,
        epsilon_closures=all_closures,
        conversion_steps=steps,
        has_trap_state=has_trap,
    )


def simulate_dfa(dfa: DFA, input_string: str) -> Tuple[bool, List[Dict[str, str]]]:
    """Run a DFA on an input string and return acceptance result + execution trace.

    Args:
        dfa: Converted DFA instance.
        input_string: Input string over Σ (or "" / "ε" for empty string).

    Returns:
        (accepted, trace): Boolean acceptance verdict and step-by-step state trace.

    Raises:
        AutomatonValidationError: If input_string contains symbols outside Σ.
        ValueError: If a required transition is missing in an incomplete DFA.
    """
    tokens = validate_and_tokenize_input(input_string, dfa.alphabet)
    current = dfa.start_state
    trace: List[Dict[str, str]] = [
        {
            "step": "0 (Start)",
            "symbol": "ε",
            "state": current,
            "subset": "{" + ", ".join(dfa.state_mapping[current]) + "}"
            if dfa.state_mapping[current]
            else "∅",
        }
    ]

    for idx, sym in enumerate(tokens, start=1):
        if (current, sym) not in dfa.transitions:
            raise ValueError(
                f"Missing DFA transition δ'({current}, {sym}). Enable explicit trap state for total DFAs."
            )
        current = dfa.transitions[(current, sym)]
        subset_tuple = dfa.state_mapping[current]
        trace.append(
            {
                "step": str(idx),
                "symbol": sym,
                "state": current,
                "subset": "{" + ", ".join(subset_tuple) + "}" if subset_tuple else "∅",
            }
        )

    return (current in dfa.final_states), trace


def simulate_enfa(enfa: EpsilonNFA, input_string: str) -> Tuple[bool, List[Dict[str, str]]]:
    """Simulate an ε-NFA directly via active-state set tracking for equivalence verification.

    Args:
        enfa: Original EpsilonNFA instance.
        input_string: Input string over Σ (or "" / "ε" for empty string).

    Returns:
        (accepted, trace): Boolean acceptance verdict and active state sets at each step.

    Raises:
        AutomatonValidationError: If input_string contains symbols outside Σ.
    """
    tokens = validate_and_tokenize_input(input_string, enfa.alphabet)
    active = compute_epsilon_closure({enfa.start_state}, enfa.transitions)

    def _fmt(s: FrozenSet[str]) -> str:
        ordered = _ordered_subset(s, enfa.states)
        return "{" + ", ".join(ordered) + "}" if ordered else "∅"

    trace: List[Dict[str, str]] = [
        {
            "step": "0 (Start ε-closure)",
            "symbol": "ε",
            "active_states": _fmt(active),
        }
    ]

    for idx, sym in enumerate(tokens, start=1):
        moved = move(active, sym, enfa.transitions)
        active = compute_epsilon_closure(moved, enfa.transitions)
        trace.append(
            {
                "step": str(idx),
                "symbol": sym,
                "active_states": _fmt(active),
            }
        )

    return bool(active & enfa.final_states), trace
