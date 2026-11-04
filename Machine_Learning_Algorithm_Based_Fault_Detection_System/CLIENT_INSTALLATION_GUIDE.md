# Client installation guide — v1.0.0

## Requirements

Windows 10/11, 64-bit Python 3.11 or later, and internet access (or an approved package cache/mirror) for the first dependency installation. No administrator privilege is required.

## Installation

1. Extract `Three_Phase_Fault_Detection_v1.0.0_FINAL.zip` to a short local path such as `C:\Three_Phase_Fault_Detection`. Avoid deeply nested folders: DSS-Python's native OpenDSS library can exceed the Windows path-length limit during installation.
2. Open PowerShell in the extracted project folder.
3. Run:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_environment.ps1
   ```

4. Confirm the output reports DSS-Python and scikit-learn versions.

## Demonstration and interface

```powershell
cmd.exe /c run_demo.bat
cmd.exe /c launch_interface.bat
```

The demo uses supplied trained models and does not retrain them. Results appear in `results/objective_iii/`. For live LL, LLG and LLL scenarios or full reproduction, read `docs/operating_modes.md`.
