param(
    [string]$Port = "COM5",
    [string]$OutputDirectory = $PSScriptRoot
)
$ErrorActionPreference = "Stop"
$directory = (Resolve-Path $OutputDirectory).ProviderPath
$prefix = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssfffZ")
$logPath = Join-Path $directory "$prefix-execution.log"
$actionsPath = Join-Path $directory "$prefix-actions.csv"
$logStream = [IO.File]::Open($logPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
$writer = [IO.StreamWriter]::new($logStream, [Text.UTF8Encoding]::new($false))
$writer.AutoFlush = $true
$serial = [IO.Ports.SerialPort]::new($Port, 115200)
$serial.Encoding = [Text.Encoding]::UTF8
$serial.NewLine = "`n"
$serial.WriteTimeout = 2000
$actions = @(
    @{ At = 2; Name = "Encoder without a session"; Command = "encoder 1" },
    @{ At = 4; Name = "OK without a session"; Command = "ok" },
    @{ At = 6; Name = "Cancel without a session"; Command = "cancel" },
    @{ At = 8; Name = "Reject zero encoder steps"; Command = "encoder 0" },
    @{ At = 10; Name = "Reject nonnumeric encoder steps"; Command = "encoder nope" },
    @{ At = 12; Name = "Reject unknown command"; Command = "unknown" },
    @{ At = 14; Name = "Reject oversized command"; Command = ("x" * 300) },
    @{ At = 16; Name = "Reject empty card identifier"; Command = "card " },
    @{ At = 18; Name = "Attempt authentication with a test identifier"; Command = "card TRACE-NO-SUCH-CARD" },
    @{ At = 36; Name = "Encoder after authentication attempt"; Command = "encoder -1" },
    @{ At = 40; Name = "OK after authentication attempt"; Command = "ok" },
    @{ At = 44; Name = "Cancel after authentication attempt"; Command = "cancel" },
    @{ At = 48; Name = "Second test card"; Command = "card TRACE-SECOND-CARD" }
)
$sent = [Collections.Generic.List[object]]::new()
$timer = [Diagnostics.Stopwatch]::new()
try {
    $serial.Open()
    $writer.WriteLine(("[HOST {0}] Attached to {1}; normal firmware; waiting for idle/LOGIN." -f [DateTime]::UtcNow.ToString("o"), $Port))
    $baselineTimer = [Diagnostics.Stopwatch]::StartNew()
    $baselineText = ""
    while ($baselineText -notmatch "machine=idle phase=LOGIN") {
        if ($baselineTimer.Elapsed.TotalSeconds -ge 45) {
            throw "Timed out waiting for idle/LOGIN. Reset normal firmware before capturing."
        }
        $chunk = $serial.ReadExisting()
        $writer.Write($chunk)
        $baselineText += $chunk
        if ($baselineText.Length -gt 8192) {
            $baselineText = $baselineText.Substring($baselineText.Length - 8192)
        }
        Start-Sleep -Milliseconds 20
    }
    $writer.WriteLine(("`n[HOST {0}] Idle/LOGIN observed; starting 60-second action window." -f [DateTime]::UtcNow.ToString("o")))
    $timer.Start()
    $next = 0
    while ($timer.Elapsed.TotalSeconds -lt 60) {
        $writer.Write($serial.ReadExisting())
        if ($next -lt $actions.Count -and $timer.Elapsed.TotalSeconds -ge $actions[$next].At) {
            $action = $actions[$next]
            $utc = [DateTime]::UtcNow.ToString("o")
            $elapsed = $timer.Elapsed.TotalSeconds.ToString("F3", [Globalization.CultureInfo]::InvariantCulture)
            $serial.WriteLine($action.Command)
            $writer.WriteLine(("`n[HOST {0} +{1}s] SENT {2}: {3}" -f $utc, $elapsed, $action.Name, $action.Command))
            $sent.Add([pscustomobject]@{
                HostUtc = $utc
                ElapsedSeconds = $elapsed
                Action = $action.Name
                Command = $action.Command
            })
            $next++
        }
        Start-Sleep -Milliseconds 20
    }
    $writer.Write($serial.ReadExisting())
    $writer.WriteLine(("`n[HOST {0}] Capture complete; {1} commands sent." -f [DateTime]::UtcNow.ToString("o"), $sent.Count))
    if ($sent.Count -ne $actions.Count) {
        throw "Capture ended before all commands were sent."
    }
} catch {
    $writer.WriteLine(("`n[HOST {0}] CAPTURE FAILED: {1}" -f [DateTime]::UtcNow.ToString("o"), $_.Exception.Message))
    throw
} finally {
    if ($serial.IsOpen) { $serial.Close() }
    $serial.Dispose()
    $writer.Dispose()
    $sent | Export-Csv -LiteralPath $actionsPath -NoTypeInformation -Encoding UTF8
}
Write-Output "Execution log: $logPath"
Write-Output "Actions: $actionsPath"
