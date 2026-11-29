# Runs every test with one command and makes a coverage report.
& "$PSScriptRoot\.venv\Scripts\python.exe" -m pytest "$PSScriptRoot\tests" --cov="$PSScriptRoot\src\thebear" --cov-report=term --cov-report=html:"$PSScriptRoot\htmlcov" @args
exit $LASTEXITCODE
