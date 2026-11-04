# Delivery contents

This folder is a self-contained Windows delivery for the research project.

- `setup_environment.ps1` creates a local `.venv`, installs the open-source dependencies, and checks OpenDSS, configuration and the supplied models.
- `run_demo.bat` executes representative normal and LG OpenDSS cases without retraining.
- `run_full_experiment.bat` regenerates the experimental workflow and executes the tests.
- `launch_interface.bat` starts the interactive Streamlit application.
- `config`, `opendss_models`, `src`, `scripts`, and `tests` contain the executable implementation.
- `datasets/processed`, `trained_models`, and `results` contain the representative data, persisted artefacts, and reproducible evidence.
- `docs` contains the user manual, operating-modes quick reference, mathematical/technical documentation, traceability matrix, demonstration guide, and validation reports.
- `research_documentation` contains evidence-traceable drafts of Chapters Four and Five, the Chapters One to Three revision register, figure/table index, mathematical appendix, defence guide, and limitations register. The original Chapters One to Three reference PDF remains excluded and unchanged.

Excluded intentionally: virtual environments, Python/editor caches, temporary data, Git metadata, source prompt files, the source-reference folder, and development coverage logs. `MANIFEST.sha256` provides SHA-256 hashes for the delivered files.
