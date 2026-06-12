# Run this script once as Administrator to register the daily 11:30 AM task

$taskName   = "InstagramWhatsAppNotify"
$batFile    = "E:\stotodoo\Claude\automation\run_notify.bat"
$logDir     = "E:\stotodoo\Claude\automation\logs"

# Create logs directory if it doesn't exist
if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
    Write-Host "Created logs directory: $logDir"
}

# Remove existing task if present
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Removed existing task."
}

$action  = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$batFile`""
$trigger = New-ScheduledTaskTrigger -Daily -At "11:30AM"
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask `
    -TaskName $taskName `
    -Action   $action `
    -Trigger  $trigger `
    -Settings $settings `
    -Description "Daily Instagram → WhatsApp notification at 11:30 AM" `
    -RunLevel Highest

Write-Host ""
Write-Host "✅ Task '$taskName' registered successfully!"
Write-Host "   Runs every day at 11:30 AM."
Write-Host "   Logs: $logDir\notify.log"
