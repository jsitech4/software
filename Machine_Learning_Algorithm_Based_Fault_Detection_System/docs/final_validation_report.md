# Final validation report

## Completion and execution record

The four research objectives are implemented and were validated in the stated Windows environment. The full automated suite was executed with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=results\objective_iv\final_seed_20261104\pytest-results.xml
```

It completed with **19 passed** in **21.11 s**. The tests cover the mathematical solver, OpenDSS data acquisition and fault cases, preprocessing/model persistence and hybrid inference, Objective III outputs/interface behaviour, and held-out Objective IV evaluation exports.

## Engineering evidence

| Area | Actual outcome |
| --- | --- |
| Objective I solver | Converged in 8 iterations; KCL residual `2.8422e-14 A`, KVL residual `0 V`, and recursive/OpenDSS agreement remained below the configured acceptance limits. |
| Objective II | Genuine OpenDSS scenarios produced 576 standard events (288 NORMAL; 72 for each fault category); persisted NN, SVM and feature-schema artefacts load for inference. |
| Objective III | Quick normal and LG simulations exported measurements and metadata; the batch workflow completed 13 scenarios. The Streamlit interface was validated through its application test and local HTTP startup. |
| Objective IV held-out evaluation | 960 separately versioned events; NN accuracy `0.8403`, detection F1 `0.8099`; SVM fault-only accuracy `0.7778`; hybrid accuracy `0.8264`, macro-F1 `0.7895`. |

The independently implemented solver model is a grounded-wye, radial, steady-state phasor approximation. OpenDSS results are also steady-state phasors. Neither represents electromagnetic transients, protection timing, arc physics, nor site measurements.

## Portability verification

The final archive was extracted into a separate sibling directory, independent of the development workspace. The extracted delivery contained all required launch/configuration/model artefacts, no excluded cache/environment/Git/prompt files, and no reference to the original development-root path.

`setup_environment.ps1` created a new project-local virtual environment, installed the pinned dependencies from the internet/cache, installed the project, and verified DSS-Python `0.15.7` and scikit-learn `1.9.1`. Internet access is therefore required for a first installation unless the required Python packages are already cached or supplied through an approved package mirror.

`run_demo.bat` then executed real OpenDSS scenarios from the extracted project and exported their measurements and metadata:

- Normal case: `SUCCESS`, NN `NORMAL`, hybrid diagnosis `NORMAL`.
- LG case at the process bus with 0.1 ohm fault resistance: `SUCCESS`, NN `FAULT`, hybrid diagnosis `LG`.

The delivered `launch_interface.bat` was started from the extracted project after the headless Streamlit configuration was added. Its local HTTP endpoint returned **200**. The test process was then stopped deliberately. The complete re-generation launcher was not rerun from the extracted copy because it would duplicate the already completed development full workflow; the extracted setup, genuine simulations, inference, exports, and interface launch were all executed.
