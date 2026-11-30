<#
  Wordnote 巡检 + 自愈（幂等，供计划任务 Wordnote-Service 每分钟调用）

  体检三项：
    1) Wordnote   http://127.0.0.1:8100/api/health  的 ok 是否为 true
    2) Supertonic 127.0.0.1:8090 是否在监听
    3) Supertonic watchdog 进程（*supertonic*watchdog.py*）是否活着

  行为：
    - 三项全过 → 静默退出（不写日志，避免每分钟刷盘）
    - 任意一项不过 → 写 autostart.log → 调 start-all.ps1 修复 → 再体检一次
    - 退出码：0 = 正常或已修复；1 = 修复后仍不健康（交给任务计划程序重试）

  手动跑一次：powershell -ExecutionPolicy Bypass -File scripts\autostart-wordnote.ps1
#>
$ErrorActionPreference = "SilentlyContinue"

$root     = Split-Path -Parent $PSScriptRoot
$logDir   = Join-Path $root "data\logs"
$log      = Join-Path $logDir "autostart.log"
$startAll = Join-Path $PSScriptRoot "start-all.ps1"
$webPort  = 8100
$ttsPort  = 8090

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Log([string]$m) {
  Add-Content -Path $log -Value ("[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m) -Encoding UTF8
}

function Get-AppOk {
  try {
    $h = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/api/health" -f $webPort) -TimeoutSec 6
    return [bool]$h.ok
  } catch { return $false }
}

function Get-PortOk([int]$p) {
  return [bool](Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue)
}

function Get-WatchdogOk {
  $p = Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*supertonic*watchdog.py*" }
  return [bool]$p
}

$app = Get-AppOk
$tts = Get-PortOk $ttsPort
$wd  = Get-WatchdogOk

if ($app -and $tts -and $wd) { exit 0 }

Log ("异常：app=$app tts=$tts watchdog=$wd → 调 start-all.ps1")
try {
  & $startAll | Out-Null
} catch {
  Log ("start-all 抛错：" + $_.Exception.Message)
}

Start-Sleep -Seconds 2
$app2 = Get-AppOk
$tts2 = Get-PortOk $ttsPort
$wd2  = Get-WatchdogOk
Log ("修复后：app=$app2 tts=$tts2 watchdog=$wd2")

# 日志超过 2MB 裁到尾部 800 行
if ((Test-Path $log) -and ((Get-Item $log).Length -gt 2MB)) {
  $tail = Get-Content $log -Tail 800
  Set-Content -Path $log -Value $tail -Encoding UTF8
}

if ($app2) { exit 0 } else { exit 1 }
