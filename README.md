# ε-NFA → DFA Conversion Simulator (CSET302 Project)

**Group ID:** `YOUR_GROUP_ID`  
**Course Faculty:** `YOUR_FACULTY_NAME`  
**Course:** CSET302 – Automata Theory and Computability  
**Institution:** School of Computer Science and Engineering Technology (SCSET), Bennett University  

## Overview
This simulator converts a formal **Non-Deterministic Finite Automaton with ε-transitions ($arepsilon$-NFA)** $M = (Q, \Sigma, \delta, q_0, F)$ into an equivalent **Deterministic Finite Automaton (DFA)** $M' = (Q', \Sigma, \delta', q'_0, F')$ using **ε-Closure Computation** and **Subset (Powerset) Construction**. Beyond static conversion, it provides an interactive step-by-step construction log, visual Graphviz state diagrams, and a **Dual String Equivalence Simulator** that executes input strings on both machines simultaneously to verify $L(M) = L(M')$.

## Supported features
* **5-Tuple Input & Strict Validation:** Validates states $Q$, input alphabet $\Sigma$, start state $q_0 \in Q$, accepting states $F \subseteq Q$, and transition rules $\delta: Q \times (\Sigma \cup \{\varepsilon\}) \rightarrow \mathcal{P}(Q)$.
* **Cycle-Safe $\varepsilon$-Closure Computation:** Computes and displays $\varepsilon\text{-closure}(q)$ for every state $q \in Q$ using visited-set DFS traversal, safely handling $\varepsilon$-cycles.
* **Step-by-Step Subset Construction:** Logs every BFS queue expansion step (`Current DFA State`, `NFA Subset`, `Symbol`, `move(S, a)`, `ε-closure(move)`, `Target DFA State`).
* **Explicit Trap/Dead State Handling:** Automatically routes missing transitions $\delta'(S, a) = \emptyset$ to an explicit trap state `D_dead = ∅` so the output DFA is strictly total.
* **Visual State Diagrams:** Renders side-by-side Graphviz diagrams for the input $\varepsilon$-NFA and converted DFA (marking start states with entry arrows and accepting states with double circles).
* **Dual String Equivalence Simulator:** Traces any string $w \in \Sigma^*$ (including empty string $\varepsilon$) across both the $\varepsilon$-NFA and converted DFA simultaneously.
* **Built-in Pedagogical Presets & Automated Test Suite:** Includes 5 curated presets and 9 automated `pytest` verification cases (`T01`–`T08` + exhaustive language equivalence).

## Technology stack and dependencies
* **Language:** Python 3.10+
* **Web UI Framework:** Streamlit (`>= 1.38.0`)
* **Tabular Data Formatting:** Pandas (`>= 2.2.0`)
* **Diagram Visualization:** Graphviz DOT (`graphviz >= 0.20.3`, rendered natively via `st.graphviz_chart`)
* **Automated Testing:** Pytest (`>= 8.0.0`)
* **Supported OS:** Windows 10/11, macOS, and Linux

## Installation
1. Clone or extract the project archive `GroupID_EpsilonNFA_to_DFA_Milestone2/` and open a terminal inside the root folder:
   ```bash
   cd GroupID_EpsilonNFA_to_DFA_Milestone2
   ```
2. *(Optional)* Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate        # On Windows: venv\Scripts\activate
   ```
3. Install required Python dependencies:
   ```bash
   pip install -r SourceCode/requirements.txt
   ```

## How to run
Launch the interactive web application from the project root directory using Streamlit:
```bash
streamlit run SourceCode/app.py
```
* **Entry Point:** `SourceCode/app.py`
* Once started, open the local URL displayed in the terminal (typically `http://localhost:8501`) in your browser.

## Example
**Sample Automaton ($M$ recognizing $(a \mid b)^*ab$):**
* **States ($Q$):** `q0, q1, q2, q3`
* **Alphabet ($\Sigma$):** `a, b`
* **Start State ($q_0$):** `q0`
* **Accepting States ($F$):** `q3`
* **Transitions ($\delta$):**
  ```text
  q0, a -> q0
  q0, b -> q0
  q0, ε -> q1
  q1, a -> q2
  q2, b -> q3
  ```
* **Computed $\varepsilon$-Closures:**
  * $\varepsilon\text{-closure}(q_0) = \{q_0, q_1\}$
  * $\varepsilon\text{-closure}(q_1) = \{q_1\}$, $\varepsilon\text{-closure}(q_2) = \{q_2\}$, $\varepsilon\text{-closure}(q_3) = \{q_3\}$
* **Generated Equivalent DFA ($M'$):**
  * `→ D0 = {q0, q1}`: on `a -> D1`, on `b -> D0`
  * `D1 = {q0, q1, q2}`: on `a -> D1`, on `b -> D2`
  * `* D2 = {q0, q1, q3}` (Accepting): on `a -> D1`, on `b -> D0`
* **Sample String Simulation:**
  * Input `w = "aab"` $\rightarrow$ Trace `D0 -> D1 -> D1 -> D2` $\rightarrow$ **ACCEPT** on both $\varepsilon$-NFA and DFA.
  * Input `w = "aba"` $\rightarrow$ Trace `D0 -> D1 -> D2 -> D1` $\rightarrow$ **REJECT** on both $\varepsilon$-NFA and DFA.

## Project structure
```text
GroupID_EpsilonNFA_to_DFA_Milestone2/
├── Report/                     # Milestone-II technical report (.pdf and .docx)
├── SourceCode/
│   ├── app.py                  # Streamlit UI entry point and interactive tabs
│   ├── automata_engine.py      # ε-closure, Subset Construction, DFA & ε-NFA simulators
│   ├── validator.py            # 5-tuple & input alphabet validation rules
│   ├── visualizer.py           # Graphviz DOT diagram generator for ε-NFA and DFA
│   └── requirements.txt        # Python package dependencies
├── TestCases/
│   ├── presets.json            # Built-in sample automata definitions
│   └── test_simulator.py       # Pytest verification suite (T01–T08 + equivalence checks)
├── Screenshots/                # Captured simulator UI and test evidence screenshots
└── README.md                   # Setup, usage, repository map, and documentation
```

## Testing
Run the automated verification test suite using `pytest`:
```bash
pytest TestCases/test_simulator.py -v
```
**Expected Output:** All 9 unit and equivalence tests (`test_t01_normal_accepted_string` through `test_t08_malformed_automaton_definition` and `test_exhaustive_language_equivalence_up_to_length_5`) pass with status `PASSED`.

## Known limitations and troubleshooting
* **Worst-Case State Explosion:** Converting an $\varepsilon$-NFA with $|Q|$ states can theoretically produce up to $2^{|Q|}$ reachable DFA states in pathological cases (e.g., recognizing the $n$-th symbol from the end). For classroom readability, automata with $|Q| \le 12$ are recommended.
* **Unminimized Output DFA:** Subset Construction produces a deterministic automaton with no unreachable states, but equivalent states are not merged (Hopcroft DFA minimization is planned as future scope).
* **Troubleshooting `ε` Input:** Both `ε` and ASCII aliases `eps` / `epsilon` are automatically normalized in transition definitions; for empty string testing, leave the string input box blank or enter `ε`.

## Team contributions and acknowledgements
* **Krishna Kumar (`s24cseu0923`):** Team Lead; designed and implemented `automata_engine.py` ($arepsilon$-closure, Subset Construction, trap-state logic) and authored `README.md`.
* **Arin Sood (`s24cseu1299`):** Simulation & Validation Engineer; implemented `validator.py`, dual $\varepsilon$-NFA/DFA string tracing, and the automated `pytest` suite (`TestCases/test_simulator.py`).
* **Aayush Rana (`s24cseu1300`):** UI & Visualization Developer; built the Streamlit interface (`app.py`) and Graphviz state-diagram renderer (`visualizer.py`).
* **Daksh Basera (`s24cseu0850`):** Systems Analyst & Documentation Lead; curated `TestCases/presets.json`, structured the repository package, and compiled the Milestone-II technical report and presentation.
* **Acknowledgements:** Course CSET302 (Automata Theory and Computability), School of Computer Science and Engineering Technology (SCSET), Bennett University; reference verification cross-checked with JFLAP and Hopcroft, Motwani & Ullman (*Introduction to Automata Theory, Languages, and Computation*).
