Write-Host "Stopping/removing Jarvis Windows service (requires Admin)..." -ForegroundColor Cyan

python -m jarvis.service.windows_service stop
python -m jarvis.service.windows_service remove

Write-Host "Done." -ForegroundColor Green

