Write-Host "Installing Jarvis Windows service (requires Admin)..." -ForegroundColor Cyan

# Offline-first defaults for service
$env:JARVIS_VOICE_MODE = "offline"
$env:JARVIS_OFFLINE_LISTEN_SECONDS = "8"

python -m jarvis.service.windows_service install
python -m jarvis.service.windows_service start

Write-Host "Done. Service name: JarvisAssistant" -ForegroundColor Green
Write-Host "Health check: http://127.0.0.1:8123/health" -ForegroundColor Yellow

