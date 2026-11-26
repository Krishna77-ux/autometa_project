"""
CSET302 – Automata Theory and Computability
Interactive ε-NFA to DFA Conversion Simulator (Streamlit Entry Point)

Authors:
- Krishna Kumar (s24cseu0923)
- Arin Sood (s24cseu1299)
- Aayush Rana (s24cseu1300)
- Daksh Basera (s24cseu0850)
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

import pandas as pd
import streamlit as st

from automata_engine import (
    EpsilonNFA,
    convert_enfa_to_dfa,
    simulate_dfa,
    simulate_enfa,
)
from validator import AutomatonValidationError, normalize_symbol
from visualizer import generate_dfa_dot, generate_enfa_dot

st.set_page_config(
    page_title="ε-NFA → DFA Simulator | CSET302",
    page_icon="⚙️",
    layout="wide",
)

FALLBACK_PRESETS = {
    "1. Ends with 'ab' (M1 Validation Example)": {
        "description": "Recognizes (a|b)*ab using an ε-transition from q0 to q1.",
        "states": ["q0", "q1", "q2", "q3"],
        "alphabet": ["a", "b"],
        "start_state": "q0",
        "final_states": ["q3"],
        "transitions_text": "q0, a -> q0\nq0, b -> q0\nq0, ε -> q1\nq1, a -> q2\nq2, b -> q3",
        "sample_accept": "aab",
        "sample_reject": "aba",
    },
    "2. Epsilon-Accepting Start State": {
        "description": "Accepts empty string ε because q1 ∈ ε-closure(q0) and q1 ∈ F.",
        "states": ["q0", "q1", "q2"],
        "alphabet": ["0", "1"],
        "start_state": "q0",
        "final_states": ["q1"],
        "transitions_text": "q0, ε -> q1\nq0, 0 -> q2\nq2, 1 -> q1",
        "sample_accept": "ε",
        "sample_reject": "0",
    },
    "3. Epsilon-Cycle Loop": {
        "description": "Contains an ε-cycle q0 ↔ q1 to verify cycle-safe closure traversal.",
        "states": ["q0", "q1", "q2"],
        "alphabet": ["a", "b"],
        "start_state": "q0",
        "final_states": ["q2"],
        "transitions_text": "q0, ε -> q1\nq1, ε -> q0\nq1, a -> q2\nq2, b -> q2",
        "sample_accept": "ab",
        "sample_reject": "b",
    },
    "4. Incomplete Transitions (Trap State Demo)": {
        "description": "Demonstrates explicit dead/trap state D_dead = ∅ creation for missing transitions.",
        "states": ["q0", "q1"],
        "alphabet": ["a", "b"],
        "start_state": "q0",
        "final_states": ["q1"],
        "transitions_text": "q0, a -> q1",
        "sample_accept": "a",
        "sample_reject": "b",
    },
    "5. Unreachable State Pruning": {
        "description": "Includes isolated unreachable state q_iso which subset construction prunes.",
        "states": ["q0", "q1", "q_iso"],
        "alphabet": ["a", "b"],
        "start_state": "q0",
        "final_states": ["q1"],
        "transitions_text": "q0, a -> q1\nq1, b -> q1\nq_iso, a -> q1",
        "sample_accept": "ab",
        "sample_reject": "aa",
    },
}


def load_presets() -> dict:
    """Load presets from TestCases/presets.json if available, else use embedded defaults."""
    preset_path = Path(__file__).resolve().parent.parent / "TestCases" / "presets.json"
    if preset_path.exists():
        try:
            with open(preset_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return FALLBACK_PRESETS
    return FALLBACK_PRESETS


def parse_transitions_text(raw_text: str) -> Dict[Tuple[str, str], Set[str]]:
    """Parse line-by-line transition rules of the form 'src, symbol -> dst1, dst2'."""
    transitions: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "->" not in line:
            raise AutomatonValidationError(
                f"Line {line_no}: Missing '->' separator in '{line}'. Expected format: q0, a -> q1"
            )
        lhs, rhs = line.split("->", 1)
        if "," not in lhs:
            raise AutomatonValidationError(
                f"Line {line_no}: Left-hand side '{lhs}' must be 'state, symbol'."
            )
        src_raw, sym_raw = lhs.split(",", 1)
        src = src_raw.strip()
        sym = normalize_symbol(sym_raw)
        targets = [t.strip() for t in rhs.split(",") if t.strip()]
        if not targets:
            raise AutomatonValidationError(
                f"Line {line_no}: No target state specified after '->' in '{line}'."
            )
        transitions[(src, sym)].update(targets)
    return dict(transitions)


def main() -> None:
    st.title("⚙️ ε-NFA → DFA Conversion Simulator")
    st.caption(
        "CSET302 – Automata Theory and Computability | Step-by-Step ε-Closure, Subset Construction & Dual Equivalence Verification"
    )

    presets = load_presets()
    preset_names = list(presets.keys())

    with st.sidebar:
        st.header("1. Automaton Configuration")
        selected_preset = st.selectbox("Load Example Preset", preset_names, index=0)
        preset = presets[selected_preset]
        st.info(preset["description"])

        states_str = st.text_input(
            "States Q (comma-separated)",
            value=", ".join(preset["states"]),
        )
        alphabet_str = st.text_input(
            "Alphabet Σ (comma-separated, excluding ε)",
            value=", ".join(preset["alphabet"]),
        )
        start_state = st.text_input(
            "Start State q₀",
            value=preset["start_state"],
        ).strip()
        final_states_str = st.text_input(
            "Accepting States F (comma-separated)",
            value=", ".join(preset["final_states"]),
        )
        transitions_text = st.text_area(
            "Transitions δ (Format: state, symbol -> target1, target2)",
            value=preset["transitions_text"],
            height=170,
            help="Use 'ε' or 'eps' for epsilon transitions.",
        )
        explicit_trap = st.checkbox(
            "Create explicit Trap/Dead state (D_dead = ∅)",
            value=True,
            help="Routes missing transitions to D_dead so the resulting DFA transition function δ' is total.",
        )

    states = [s.strip() for s in states_str.split(",") if s.strip()]
    alphabet = [a.strip() for a in alphabet_str.split(",") if a.strip()]
    final_states = {f.strip() for f in final_states_str.split(",") if f.strip()}

    try:
        transitions = parse_transitions_text(transitions_text)
        enfa = EpsilonNFA(
            states=states,
            alphabet=alphabet,
            transitions=transitions,
            start_state=start_state,
            final_states=final_states,
        )
        dfa = convert_enfa_to_dfa(enfa, explicit_trap_state=explicit_trap)
    except AutomatonValidationError as err:
        st.error(f"**Validation Error:** {err}")
        st.stop()

    # Summary KPI Banner
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("ε-NFA States |Q|", len(enfa.states))
    col2.metric("Reachable DFA States |Q'|", len(dfa.states))
    col3.metric("DFA Start State q₀'", f"{dfa.start_state} = {{{', '.join(dfa.state_mapping[dfa.start_state])}}}")
    col4.metric("DFA Accepting States |F'|", len(dfa.final_states))

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1️⃣ ε-Closures",
            "2️⃣ Subset Construction & DFA Table",
            "3️⃣ Visual State Diagrams",
            "4️⃣ Dual String Equivalence Tester",
        ]
    )

    # Tab 1: Epsilon Closures
    with tab1:
        st.subheader("Step 1: ε-Closure Computation for Every State q ∈ Q")
        st.markdown(
            "The **ε-closure** of a state $q$, denoted $\varepsilon\text{-closure}(q)$, is the set of all states reachable from $q$ using zero or more $\varepsilon$-transitions."
        )
        closure_rows = [
            {
                "State (q)": q,
                "ε-closure(q)": "{" + ", ".join(closure) + "}",
                "Contains Accepting State?": "Yes" if set(closure) & enfa.final_states else "No",
            }
            for q, closure in dfa.epsilon_closures.items()
        ]
        st.dataframe(pd.DataFrame(closure_rows), use_container_width=True, hide_index=True)

    # Tab 2: Subset Construction & Final DFA Table
    with tab2:
        st.subheader("Step 2A: Step-by-Step Subset Construction Log")
        step_rows = [
            {
                "Step": s.step_num,
                "Current DFA State": s.current_label,
                "NFA Subset": "{" + ", ".join(s.current_subset) + "}" if s.current_subset else "∅",
                "Symbol (a)": s.symbol,
                "move(S, a)": "{" + ", ".join(s.move_set) + "}" if s.move_set else "∅",
                "ε-closure(move)": "{" + ", ".join(s.closure_set) + "}" if s.closure_set else "∅",
                "Target DFA State": s.target_label,
                "Discovered New State?": "Yes ✨" if s.is_new_state else "No",
            }
            for s in dfa.conversion_steps
        ]
        st.dataframe(pd.DataFrame(step_rows), use_container_width=True, hide_index=True)

        st.subheader("Step 2B: Equivalent DFA Transition Table M' = (Q', Σ, δ', q₀', F')")
        dfa_rows = []
        for d_state in dfa.states:
            prefix = ""
            if d_state == dfa.start_state:
                prefix += "→ "
            if d_state in dfa.final_states:
                prefix += "* "
            subset_vals = dfa.state_mapping[d_state]
            row = {
                "DFA State": f"{prefix}{d_state}",
                "ε-NFA Subset": "{" + ", ".join(subset_vals) + "}" if subset_vals else "∅ (Trap)",
                "Accepting?": "Yes" if d_state in dfa.final_states else "No",
            }
            for sym in dfa.alphabet:
                row[f"Input '{sym}'"] = dfa.transitions.get((d_state, sym), "—")
            dfa_rows.append(row)
        st.dataframe(pd.DataFrame(dfa_rows), use_container_width=True, hide_index=True)

    # Tab 3: Visual Diagrams
    with tab3:
        st.subheader("Step 3: State Diagram Comparison (ε-NFA vs. Equivalent DFA)")
        left_col, right_col = st.columns(2)
        enfa_dot = generate_enfa_dot(enfa)
        dfa_dot = generate_dfa_dot(dfa)

        with left_col:
            st.markdown("**Input ε-NFA ($M$)**")
            st.graphviz_chart(enfa_dot, use_container_width=True)
            with st.expander("View ε-NFA Graphviz DOT Source"):
                st.code(enfa_dot, language="dot")

        with right_col:
            st.markdown("**Equivalent Converted DFA ($M'$)**")
            st.graphviz_chart(dfa_dot, use_container_width=True)
            with st.expander("View DFA Graphviz DOT Source"):
                st.code(dfa_dot, language="dot")

    # Tab 4: Dual String Equivalence Simulator
    with tab4:
        st.subheader("Step 4: Dual String Simulator & Language Equivalence Check")
        st.markdown(
            r"Test any input string $w \in \Sigma^*$ on **both** the original $\varepsilon$-NFA and the converted DFA simultaneously to verify $w \in L(M) \iff w \in L(M')$."
        )

        btn_c1, btn_c2, btn_c3 = st.columns(3)
        if "test_str" not in st.session_state:
            st.session_state.test_str = preset.get("sample_accept", "")

        if btn_c1.button("Load Preset Accepted String"):
            st.session_state.test_str = preset.get("sample_accept", "")
        if btn_c2.button("Load Preset Rejected String"):
            st.session_state.test_str = preset.get("sample_reject", "")
        if btn_c3.button("Test Empty String (ε)"):
            st.session_state.test_str = "ε"

        user_input = st.text_input(
            "Enter Input String w (leave blank or enter 'ε' for empty string):",
            key="test_str",
        )

        try:
            enfa_acc, enfa_trace = simulate_enfa(enfa, user_input)
            dfa_acc, dfa_trace = simulate_dfa(dfa, user_input)

            if enfa_acc == dfa_acc:
                verdict = "ACCEPTED ✅" if dfa_acc else "REJECTED ❌"
                st.success(
                    f"**Equivalence Confirmed:** Both the ε-NFA and Converted DFA **{verdict}** the string `{user_input or 'ε'}`."
                )
            else:
                st.error("Mismatch detected between ε-NFA and DFA!")

            t_col1, t_col2 = st.columns(2)
            with t_col1:
                st.markdown("**ε-NFA Active State Set Trace**")
                st.dataframe(pd.DataFrame(enfa_trace), use_container_width=True, hide_index=True)
            with t_col2:
                st.markdown("**Converted DFA Deterministic Trace**")
                st.dataframe(pd.DataFrame(dfa_trace), use_container_width=True, hide_index=True)

        except (AutomatonValidationError, ValueError) as sim_err:
            st.error(f"**Input / Simulation Error:** {sim_err}")


if __name__ == "__main__":
    main()
