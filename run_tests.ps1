# Runs every test with one command, writes docs/test_results.csv and a coverage report.
& "$PSScriptRoot\.venv\Scripts\python.exe" -m pytest "$PSScriptRoot\tests" --tc-report --cov="$PSScriptRoot\src\thebear" --cov-report=term --cov-report=html:"$PSScriptRoot\htmlcov" @args
exit $LASTEXITCODE
