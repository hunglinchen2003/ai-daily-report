param(
    [string]$TaskName = "AI-Daily-Report-0200",
    [string]$Time = "02:00",
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BatPath = Join-Path $ProjectRoot "scripts\run_daily.bat"

if ($Remove) {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "已移除排程工作：$TaskName" -ForegroundColor Yellow
    } else {
        Write-Host "找不到排程工作：$TaskName" -ForegroundColor Gray
    }
    exit 0
}

if (-not (Test-Path $BatPath)) {
    throw "找不到執行檔：$BatPath"
}

$Action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$BatPath`"" -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -Daily -At $Time
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "每日清晨 $Time 自動收集 GitHub 最新高星軟體與 AI 新聞，透過本機 Ollama 生成報告並推播至 GitHub Pages 與 Telegram。" `
    -Force | Out-Null

Write-Host "已成功建立每日排程工作：$TaskName（每日 $Time 執行）" -ForegroundColor Green
Write-Host "執行腳本：$BatPath"
Write-Host "若要立即測試執行，可輸入：Start-ScheduledTask -TaskName '$TaskName'"
