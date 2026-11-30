<#
  注册 Wordnote 的"开机自启 + 一分钟守护"（与 BlingBeans 同一套形态）

  设计（2026-11-14 重写，替代旧的 Wordnote-Start + Wordnote-Guard 双任务）：
    1. AtStartup  +30s : 开机即起，不依赖是否已登录
    2. AtLogOn    +20s : 登录后补一次（幂等，健康就静默退出）
    3. 守护轮询  1 分钟 : 调 autostart-wordnote.ps1，健康静默、异常自动 start-all 修复
    4. S4U + Highest   : "不管用户是否登录都运行"，不存密码，跑在 session 0，
                         注销/锁屏/断 RDP 都不会连带死掉
    5. IgnoreNew       : 单实例；轮询不会叠起来
    6. PT0S            : 永不超时
  旧任务 Wordnote-Start / Wordnote-Guard 会被自动删除（它们只挂在"登录时"、无重复触发器，
  一旦实例被终止就再也不会回来）。

  卸载：scripts\uninstall-autostart.ps1
  手动看状态：scripts\status.ps1
#>
$ErrorActionPreference = "Stop"

$root     = Split-Path -Parent $PSScriptRoot
$wrapper  = Join-Path $PSScriptRoot "autostart-wordnote.ps1"
$TaskName = "Wordnote-Service"
$Legacy   = @("Wordnote-Start", "Wordnote-Guard")
$UserId   = "$env:USERDOMAIN\$env:USERNAME"

if (-not (Test-Path $wrapper)) { throw "找不到巡检脚本：$wrapper" }

# ---------- 动作 ----------
$action = New-ScheduledTaskAction `
  -Execute "powershell.exe" `
  -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $wrapper) `
  -WorkingDirectory $root

# ---------- 触发器 ----------
function Set-TriggerDelay($trigger, [string]$iso) {
  if ($trigger.PSObject.Properties.Name -contains 'Delay') {
    try { $trigger.Delay = $iso; return $trigger } catch { }
  }
  $p = $trigger.CimInstanceProperties['Delay']
  if ($p) { $p.Value = $iso }
  return $trigger
}

$tStartup = Set-TriggerDelay (New-ScheduledTaskTrigger -AtStartup) "PT30S"
$tLogon   = Set-TriggerDelay (New-ScheduledTaskTrigger -AtLogOn -User $UserId) "PT20S"

$watchArgs = @{
  Once               = $true
  At                 = (Get-Date).AddMinutes(-1)
  RepetitionInterval = (New-TimeSpan -Minutes 1)
  RepetitionDuration = ([TimeSpan]::FromDays(3650))
}
$tWatch = New-ScheduledTaskTrigger @watchArgs

# ---------- 设置 ----------
$settingArgs = @{
  AllowStartIfOnBatteries    = $true
  DontStopIfGoingOnBatteries = $true
  StartWhenAvailable         = $true
  MultipleInstances          = "IgnoreNew"
  RestartCount               = 3
  RestartInterval            = (New-TimeSpan -Minutes 1)
  ExecutionTimeLimit         = ([TimeSpan]::Zero)
}
$settings = New-ScheduledTaskSettingsSet @settingArgs
if ($settings.IdleSettings) { $settings.IdleSettings.StopOnIdleEnd = $false }

$principal = New-ScheduledTaskPrincipal -UserId $UserId -LogonType S4U -RunLevel Highest

# ---------- 注册（先清旧任务，避免两个任务抢同一套服务） ----------
foreach ($n in $Legacy) { Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue }
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

$registerArgs = @{
  TaskName    = $TaskName
  Action      = $action
  Trigger     = @($tStartup, $tLogon, $tWatch)
  Settings    = $settings
  Principal   = $principal
  Description = "词笺 Wordnote：开机自启(30s) + 登录补启(20s) + 每 1 分钟巡检自愈；含 Supertonic 发音服务与 watchdog；S4U 运行。"
}
Register-ScheduledTask @registerArgs | Out-Null

Write-Host "已注册计划任务：$TaskName（旧任务 $($Legacy -join ' / ') 已清理）"
Write-Host "触发器：开机+30s / 登录+20s / 每 1 分钟守护轮询"
Write-Host "运行身份：$UserId（S4U 不存密码，session 0）"
Write-Host ""
Write-Host "立即体检一次……"
# 用独立进程跑，避免 wrapper 里的 exit 把本脚本一起结束
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $wrapper
Write-Host ("巡检退出码：" + $LASTEXITCODE + "（0=健康或已修复，1=仍不健康）")
Write-Host ""
Get-ScheduledTask -TaskName "Wordnote-*" | Select-Object TaskName, State | Format-Table -AutoSize
