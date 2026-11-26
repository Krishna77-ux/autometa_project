"""
Automated Verification Suite (T01 - T08 + Exhaustive Language Equivalence)
CSET302 – Automata Theory and Computability | ε-NFA to DFA Simulator

Compatible with both standard Python unittest (`python TestCases/test_simulator.py -v`)
and pytest (`pytest TestCases/test_simulator.py -v`).
"""

import itertools
import sys
import unittest
from pathlib import Path

# Add SourceCode to import path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "SourceCode"))

from automata_engine import (
    EpsilonNFA,
    compute_epsilon_closure,
    convert_enfa_to_dfa,
    simulate_dfa,
    simulate_enfa,
)
from validator import AutomatonValidationError
from visualizer import generate_dfa_dot, generate_enfa_dot


def build_m1_validation_enfa() -> EpsilonNFA:
    """Construct the M1 manually validated ε-NFA recognizing (a|b)*ab."""
    return EpsilonNFA(
        states=["q0", "q1", "q2", "q3"],
        alphabet=["a", "b"],
        transitions={
            ("q0", "a"): {"q0"},
            ("q0", "b"): {"q0"},
            ("q0", "ε"): {"q1"},
            ("q1", "a"): {"q2"},
            ("q2", "b"): {"q3"},
        },
        start_state="q0",
        final_states={"q3"},
    )


class TestEpsilonNFAToDFASimulator(unittest.TestCase):
    """Comprehensive verification test suite aligned with CSET302 M2 Guide."""

    def test_t01_normal_accepted_string(self):
        """T01: DFA and ε-NFA both accept 'aab' on (a|b)*ab."""
        enfa = build_m1_validation_enfa()
        dfa = convert_enfa_to_dfa(enfa)

        self.assertEqual(dfa.states, ["D0", "D1", "D2"])
        self.assertEqual(dfa.final_states, {"D2"})

        dfa_accepted, dfa_trace = simulate_dfa(dfa, "aab")
        enfa_accepted, _ = simulate_enfa(enfa, "aab")

        self.assertTrue(dfa_accepted)
        self.assertTrue(enfa_accepted)
        self.assertEqual([step["state"] for step in dfa_trace], ["D0", "D1", "D1", "D2"])

    def test_t02_normal_rejected_string(self):
        """T02: DFA and ε-NFA both reject 'aba' on (a|b)*ab."""
        enfa = build_m1_validation_enfa()
        dfa = convert_enfa_to_dfa(enfa)

        dfa_accepted, dfa_trace = simulate_dfa(dfa, "aba")
        enfa_accepted, _ = simulate_enfa(enfa, "aba")

        self.assertFalse(dfa_accepted)
        self.assertFalse(enfa_accepted)
        self.assertEqual(dfa_trace[-1]["state"], "D1")

    def test_t03_unknown_symbol_in_input(self):
        """T03: Unknown symbol 'c' outside Σ = {a, b} raises AutomatonValidationError."""
        enfa = build_m1_validation_enfa()
        dfa = convert_enfa_to_dfa(enfa)

        with self.assertRaisesRegex(AutomatonValidationError, "Unknown symbol 'c'"):
            simulate_dfa(dfa, "abca")

    def test_t04_empty_string_epsilon_handling(self):
        """T04: Empty string ε evaluates to ACCEPT iff ε-closure(q0) ∩ F != ∅."""
        enfa_reject_eps = build_m1_validation_enfa()
        dfa_reject_eps = convert_enfa_to_dfa(enfa_reject_eps)
        self.assertFalse(simulate_dfa(dfa_reject_eps, "")[0])
        self.assertFalse(simulate_dfa(dfa_reject_eps, "ε")[0])

        enfa_accept_eps = EpsilonNFA(
            states=["q0", "q1"],
            alphabet=["0", "1"],
            transitions={("q0", "ε"): {"q1"}, ("q1", "0"): {"q1"}},
            start_state="q0",
            final_states={"q1"},
        )
        dfa_accept_eps = convert_enfa_to_dfa(enfa_accept_eps)
        self.assertIn("D0", dfa_accept_eps.final_states)
        self.assertTrue(simulate_dfa(dfa_accept_eps, "")[0])
        self.assertTrue(simulate_enfa(enfa_accept_eps, "ε")[0])

    def test_t05_missing_transition_trap_state(self):
        """T05: Missing transition routes cleanly to explicit trap state D_dead = ∅."""
        enfa = EpsilonNFA(
            states=["q0", "q1"],
            alphabet=["a", "b"],
            transitions={("q0", "a"): {"q1"}},
            start_state="q0",
            final_states={"q1"},
        )
        dfa = convert_enfa_to_dfa(enfa, explicit_trap_state=True)

        self.assertTrue(dfa.has_trap_state)
        self.assertIn("D_dead", dfa.states)
        self.assertEqual(dfa.transitions[("D0", "b")], "D_dead")
        self.assertEqual(dfa.transitions[("D_dead", "a")], "D_dead")
        self.assertEqual(dfa.transitions[("D_dead", "b")], "D_dead")

        accepted, trace = simulate_dfa(dfa, "ba")
        self.assertFalse(accepted)
        self.assertEqual(trace[-1]["state"], "D_dead")

    def test_t06_epsilon_cycle_termination(self):
        """T06: ε-cycle (q0 -ε-> q1 -ε-> q0) terminates without infinite loop."""
        enfa = EpsilonNFA(
            states=["q0", "q1", "q2"],
            alphabet=["a"],
            transitions={
                ("q0", "ε"): {"q1"},
                ("q1", "ε"): {"q0"},
                ("q1", "a"): {"q2"},
            },
            start_state="q0",
            final_states={"q2"},
        )
        closure_q0 = compute_epsilon_closure({"q0"}, enfa.transitions)
        self.assertEqual(closure_q0, frozenset({"q0", "q1"}))

        dfa = convert_enfa_to_dfa(enfa)
        self.assertTrue(simulate_dfa(dfa, "a")[0])
        self.assertFalse(simulate_dfa(dfa, "aa")[0])

    def test_t07_unreachable_state_pruned(self):
        """T07: Unreachable isolated state in Q is omitted from reachable DFA states Q'."""
        enfa = EpsilonNFA(
            states=["q0", "q1", "q_isolated"],
            alphabet=["a"],
            transitions={
                ("q0", "a"): {"q1"},
                ("q_isolated", "a"): {"q1"},
            },
            start_state="q0",
            final_states={"q1"},
        )
        dfa = convert_enfa_to_dfa(enfa)
        all_mapped_nfa_states = set().union(*dfa.state_mapping.values())
        self.assertNotIn("q_isolated", all_mapped_nfa_states)

    def test_t08_malformed_automaton_definition(self):
        """T08: Invalid start state or duplicate states raise AutomatonValidationError."""
        with self.assertRaises(AutomatonValidationError):
            EpsilonNFA(
                states=["q0", "q1"],
                alphabet=["a"],
                transitions={},
                start_state="q99",
                final_states={"q1"},
            )

        with self.assertRaises(AutomatonValidationError):
            EpsilonNFA(
                states=["q0", "q0"],
                alphabet=["a"],
                transitions={},
                start_state="q0",
                final_states={"q0"},
            )

    def test_exhaustive_language_equivalence_up_to_length_5(self):
        """Verify L(ε-NFA) == L(DFA) for all 63 strings in {a, b}* of length <= 5."""
        enfa = build_m1_validation_enfa()
        dfa = convert_enfa_to_dfa(enfa)

        for length in range(6):
            for chars in itertools.product(["a", "b"], repeat=length):
                w = "".join(chars)
                self.assertEqual(
                    simulate_enfa(enfa, w)[0],
                    simulate_dfa(dfa, w)[0],
                    f"Language equivalence mismatch on '{w}'",
                )

    def test_graphviz_dot_generation(self):
        """Verify Graphviz DOT diagram generation runs cleanly for both automata."""
        enfa = build_m1_validation_enfa()
        dfa = convert_enfa_to_dfa(enfa)
        enfa_dot = generate_enfa_dot(enfa)
        dfa_dot = generate_dfa_dot(dfa)
        self.assertIn("digraph EpsilonNFA", enfa_dot)
        self.assertIn("digraph ConvertedDFA", dfa_dot)


if __name__ == "__main__":
    unittest.main(verbosity=2)
