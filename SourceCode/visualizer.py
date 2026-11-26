"""
Graphviz DOT Visualization Module for ε-NFA and Converted DFA State Diagrams.
"""

from collections import defaultdict
from typing import Dict, List, Tuple

from automata_engine import DFA, EpsilonNFA


def generate_enfa_dot(enfa: EpsilonNFA) -> str:
    """Generate a Graphviz DOT representation of the input ε-NFA."""
    lines = [
        "digraph EpsilonNFA {",
        '    rankdir=LR;',
        '    bgcolor="transparent";',
        '    node [fontname="Helvetica", fontsize=11];',
        '    edge [fontname="Helvetica", fontsize=10];',
        '    __start__ [shape=none, label="", width=0, height=0];',
    ]

    for state in enfa.states:
        shape = "doublecircle" if state in enfa.final_states else "circle"
        fill = "#e8f5e9" if state in enfa.final_states else "#f8fafc"
        lines.append(
            f'    "{state}" [shape={shape}, style=filled, fillcolor="{fill}", color="#1e293b"];'
        )

    lines.append(f'    __start__ -> "{enfa.start_state}" [color="#0f172a", penwidth=1.5];')

    grouped_edges: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for (src, sym), targets in enfa.transitions.items():
        for dst in sorted(targets):
            grouped_edges[(src, dst)].append(sym)

    for (src, dst), symbols in sorted(grouped_edges.items()):
        label = ", ".join(symbols)
        style = 'style=dashed, color="#2563eb"' if "ε" in symbols else 'color="#334155"'
        lines.append(f'    "{src}" -> "{dst}" [label="{label}", {style}];')

    lines.append("}")
    return "\n".join(lines)


def generate_dfa_dot(dfa: DFA) -> str:
    """Generate a Graphviz DOT representation of the converted DFA."""
    lines = [
        "digraph ConvertedDFA {",
        '    rankdir=LR;',
        '    bgcolor="transparent";',
        '    node [fontname="Helvetica", fontsize=11];',
        '    edge [fontname="Helvetica", fontsize=10];',
        '    __start__ [shape=none, label="", width=0, height=0];',
    ]

    for state in dfa.states:
        subset = dfa.state_mapping[state]
        subset_str = "{" + ",".join(subset) + "}" if subset else "∅"
        node_label = f"{state}\n{subset_str}"
        if state == "D_dead":
            lines.append(
                f'    "{state}" [shape=circle, style="filled,dashed", fillcolor="#fee2e2", color="#991b1b", label="{node_label}"];'
            )
        elif state in dfa.final_states:
            lines.append(
                f'    "{state}" [shape=doublecircle, style=filled, fillcolor="#dcfce7", color="#166534", label="{node_label}"];'
            )
        else:
            lines.append(
                f'    "{state}" [shape=circle, style=filled, fillcolor="#eff6ff", color="#1d4ed8", label="{node_label}"];'
            )

    lines.append(f'    __start__ -> "{dfa.start_state}" [color="#0f172a", penwidth=1.5];')

    grouped_edges: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for (src, sym), dst in dfa.transitions.items():
        grouped_edges[(src, dst)].append(sym)

    for (src, dst), symbols in sorted(grouped_edges.items()):
        label = ", ".join(symbols)
        lines.append(f'    "{src}" -> "{dst}" [label="{label}", color="#334155"];')

    lines.append("}")
    return "\n".join(lines)
