$ErrorActionPreference = "Stop"

$workspace = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $workspace ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "Local virtual environment not found. Create .venv and install requirements-dev.txt first."
}

Push-Location $workspace
try {
    & $venvPython "scripts\package_lambdas.py"
    if ($LASTEXITCODE -ne 0) { throw "Lambda packaging failed." }

    terraform fmt -check -recursive
    if ($LASTEXITCODE -ne 0) { throw "Terraform formatting check failed." }

    terraform -chdir=terraform init -backend=false -input=false
    if ($LASTEXITCODE -ne 0) { throw "Terraform initialization failed." }

    terraform -chdir=terraform validate
    if ($LASTEXITCODE -ne 0) { throw "Terraform validation failed." }

    & $venvPython -m pytest -q -p no:cacheprovider
    if ($LASTEXITCODE -ne 0) { throw "Python tests failed." }

    node --check "app\frontend\app.js"
    if ($LASTEXITCODE -ne 0) { throw "Frontend JavaScript syntax check failed." }

    Write-Host "All local validation checks passed." -ForegroundColor Green
}
finally {
    Pop-Location
}
