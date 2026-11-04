# Objective I mathematical model

## Scope and conventions

This is an independent steady-state RMS phasor model of a three-phase radial low-voltage distribution network. It implements Objective I: **Generate a three-phase power distribution network model using a distribution flow recursive equation based on Kirchhoff's law.**

The phase order is A-B-C. Voltages are phase-to-neutral complex RMS phasors in volts, with the source defined as `V_an = 400/sqrt(3) angle 0 deg`, `V_bn = 400/sqrt(3) angle -120 deg`, and `V_cn = 400/sqrt(3) angle +120 deg`. Currents are RMS phasors in amperes and are positive in the physical branch direction from parent to downstream bus. Positive complex load power means consumption: `S = P + jQ` in VA. The source and all loads are grounded wye; node 0/earth is the voltage reference.

The editable values in `config/network.yaml` are **ASSUMED REPRESENTATIVE PARAMETERS - NOT FIELD MEASUREMENTS**. They must be replaced by approved facility data before claims about a specific installation are made.

## Equations

At bus `i`, the phase-voltage vector is `V_i = [V_ai, V_bi, V_ci]^T`. For branch `i -> j`, the branch-current vector is `I_ij = [I_aij, I_bij, I_cij]^T`. The full phase-domain impedance matrix contains both self and mutual terms.

For constant complex-power loads, the current injection is calculated phase by phase: `I_load,j = conj(S_load,j / V_j)`. The code stops with a numerical error if a voltage magnitude is below the configured safety floor.

With no shunt elements in this baseline, KCL is applied on each feeder by the backward recursion: `I_ij = I_load,j + sum(I_jk)`. KVL is then applied in the forward direction: `V_j = V_i - Z_ij I_ij`.

The iterative residual is `max_i ||V_i^(k+1) - V_i^k||_infinity`; convergence requires it to be no larger than the configurable voltage tolerance. Branch complex loss is `S_loss,ij = I_ij^H Z_ij I_ij`; network loss is the sum of branch losses. The implementation also exports phase magnitude/angle, voltage imbalance, and zero/positive/negative sequence components.

## Topology and equivalent OpenDSS model

The representative radial topology is `source -> main -> {process, utility}`. It includes a balanced three-phase 400 V line-to-line source, an explicit equivalent source/service impedance, two mutually coupled feeder matrices, unbalanced phasewise wye constant-PQ loads, and main/process/utility measurement buses.

`opendss_models/objective_i_network.dss` is generated from the same YAML values. Each OpenDSS `Line` uses the complete Rmatrix/Xmatrix and a unit kilometre length so its matrix entries are direct branch impedances in ohms. Phase loads use individually grounded wye connections (`bus.phase.0`). This keeps source representation, load convention, phase order, grounding, and impedance matrices aligned with the independent solver.

OpenDSS is used only as an equivalent steady-state comparator; it does not replace the explicit Python solver. This model makes no electromagnetic-transient or field-measurement claim.
