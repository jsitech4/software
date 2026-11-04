"""Streamlit Objective III interface; it runs real OpenDSS and saved-model inference."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.network.parameters import load_network
from three_phase_fault_detection.reporting.visualisations import plot_outcome, topology_figure
from three_phase_fault_detection.simulation.engine import SimulationRequest, export_outcome, simulate


ROOT = Path(__file__).resolve().parent


@st.cache_resource
def load_components():
    model = load_network(ROOT / "config" / "network.yaml")
    schema = json.loads((ROOT / "trained_models" / "feature_schema.json").read_text(encoding="utf-8"))
    diagnoser = HybridFaultDiagnoser(ROOT / "trained_models" / "nn_fault_detector.joblib", ROOT / "trained_models" / "svm_fault_classifier.joblib", schema["features"])
    return model, diagnoser


st.set_page_config(page_title="Three-Phase Fault Simulation", layout="wide")
st.title("Three-Phase OpenDSS Simulation and NN-SVM Diagnosis")
st.caption("Steady-state RMS phasor simulation only. Ground truth configuration and ML prediction are shown separately.")
model, diagnoser = load_components()

left, right = st.columns([1, 1.2])
with left:
    st.pyplot(topology_figure())
with right:
    fault = st.selectbox("Ground-truth operating condition", ["NORMAL", "LG", "LL", "LLG", "LLL"])
    options = {"NORMAL": ["NONE"], "LG": ["1", "2", "3"], "LL": ["12", "23", "31"], "LLG": ["12", "23", "31"], "LLL": ["123"]}
    phases = st.selectbox("Faulted phase combination", options[fault])
    bus = st.selectbox("Fault location", ["NONE"] if fault == "NORMAL" else list(model.measurement_buses))
    resistance = None if fault == "NORMAL" else st.number_input("Fault resistance (ohm)", min_value=0.001, max_value=100.0, value=0.1, format="%.3f")
    load = st.slider("Load scale", 0.4, 1.6, 1.0, 0.05)
    source = st.slider("Source voltage (pu)", 0.85, 1.15, 1.0, 0.01)
    noise = st.slider("Measurement noise (%)", 0.0, 5.0, 0.0, 0.1)
    run = st.button("Run actual OpenDSS simulation", type="primary")

if run:
    request = SimulationRequest(fault, phases, bus, resistance, load, source, noise)
    try:
        outcome = simulate(model, request, diagnoser)
        out = ROOT / "results" / "objective_iii" / "interactive"
        export_outcome(outcome, out)
        paths = plot_outcome(outcome, out / "figures")
        st.subheader("Results")
        first, second, third = st.columns(3)
        first.metric("Ground truth", outcome.request.fault_class)
        second.metric("NN detection", outcome.detector_output or "Unavailable")
        third.metric("Hybrid prediction", outcome.diagnosis or "Unavailable")
        st.json(outcome.metadata())
        st.dataframe(pd.DataFrame([outcome.features]).T.rename(columns={0: "value"}), use_container_width=True)
        st.image([str(path) for path in paths], caption=["Three-phase bus voltage magnitudes", "Three-phase branch current magnitudes"])
    except Exception as error:
        st.error(f"Simulation failed; no diagnosis was produced: {error}")
