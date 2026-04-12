param(
  [string]$Text = "hello jarvis",
  [string]$Token = ""
)

$body = @{ text = $Text } | ConvertTo-Json
$headers = @{}
if ($Token -ne "") { $headers["X-Jarvis-Token"] = $Token }

Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8123/command" -ContentType "application/json" -Headers $headers -Body $body

