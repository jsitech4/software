$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $projectPython)) {
    $systemPython = Get-Command python -ErrorAction SilentlyContinue
    if (-not $systemPython) { throw 'Python 3.11 or later is required but was not found on PATH.' }
    & $systemPython.Source -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 or later is required.' }
    & $systemPython.Source -m venv (Join-Path $projectRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Virtual-environment creation failed.' }
}
& $projectPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
& $projectPython -m pip install -r (Join-Path $projectRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Required dependency installation failed.' }
& $projectPython -m pip install -e $projectRoot
if ($LASTEXITCODE -ne 0) { throw 'Project installation failed.' }
$requiredFiles = @('config\network.yaml', 'config\machine_learning.yaml', 'config\simulation.yaml', 'config\evaluation.yaml', 'trained_models\nn_fault_detector.joblib', 'trained_models\svm_fault_classifier.joblib', 'trained_models\feature_schema.json')
foreach ($relativeFile in $requiredFiles) {
    if (-not (Test-Path (Join-Path $projectRoot $relativeFile))) { throw "Required project file is missing: $relativeFile" }
}
& $projectPython -c "import dss, sklearn; print('DSS-Python', dss.__version__); print('scikit-learn', sklearn.__version__)"
if ($LASTEXITCODE -ne 0) { throw 'OpenDSS/DSS-Python or scikit-learn import verification failed.' }
Write-Host 'Environment and required project artefacts verified.'
