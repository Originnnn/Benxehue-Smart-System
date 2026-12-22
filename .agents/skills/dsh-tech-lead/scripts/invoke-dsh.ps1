<#
.SYNOPSIS
    Invoke DeepSeek Harness CLI (dsh --profile headless) with UTF-8 safety and JSONL parsing.
.DESCRIPTION
    Helper script for the dsh-tech-lead skill. Sends a UTF-8 prompt via stdin to
    `dsh --profile headless --json -`, optionally logs raw JSONL events, and prints
    a structured summary (SessionId, Reason, ToolCalls, Usage, FinalResponse).
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$Prompt,

    [Parameter(Mandatory = $false)]
    [string]$PromptFile,

    [Parameter(Mandatory = $false)]
    [string]$SessionId,

    [Parameter(Mandatory = $false)]
    [ValidateSet('read-only', 'workspace-write', 'danger-full-access')]
    [string]$PermissionMode = 'danger-full-access',

    [Parameter(Mandatory = $false)]
    [ValidateSet('ask', 'never')]
    [string]$ApprovalPolicy = 'ask',

    [Parameter(Mandatory = $false)]
    [string]$WorkingDir = (Get-Location).Path,

    [Parameter(Mandatory = $false)]
    [string]$LogFile
)

$ErrorActionPreference = 'Stop'

# Enforce UTF-8 for stdin/stdout piping (critical for Vietnamese text on PowerShell 5.1)
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

if ([string]::IsNullOrWhiteSpace($Prompt) -and [string]::IsNullOrWhiteSpace($PromptFile)) {
    Write-Error "Provide either -Prompt or -PromptFile."
    exit 2
}

if (-not [string]::IsNullOrWhiteSpace($PromptFile)) {
    if (-not (Test-Path -LiteralPath $PromptFile)) {
        Write-Error "PromptFile not found: $PromptFile"
        exit 2
    }
    $Prompt = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $PromptFile).Path, [System.Text.UTF8Encoding]::new($false))
}

$dshCmd = Get-Command dsh -ErrorAction SilentlyContinue
if (-not $dshCmd) {
    Write-Error "dsh CLI not found on PATH. Enable it from DeepSeek Harness Desktop (Manage dsh Command)."
    exit 127
}

if (-not (Test-Path -LiteralPath $WorkingDir)) {
    Write-Error "WorkingDir not found: $WorkingDir"
    exit 2
}

$dshArgs = @(
    '--profile', 'headless',
    '--permission-mode', $PermissionMode,
    '--approval-policy', $ApprovalPolicy,
    '--json'
)

if (-not [string]::IsNullOrWhiteSpace($SessionId)) {
    $dshArgs += @('--session-id', $SessionId)
}

$dshArgs += '-'

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = 'cmd.exe'
$escapedArgs = ($dshArgs | ForEach-Object {
    if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
}) -join ' '
$psi.Arguments = "/c dsh $escapedArgs"
$psi.WorkingDirectory = (Resolve-Path -LiteralPath $WorkingDir).Path
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.StandardOutputEncoding = [System.Text.UTF8Encoding]::new($false)
$psi.StandardErrorEncoding = [System.Text.UTF8Encoding]::new($false)

$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi

$null = $proc.Start()

# Write UTF-8 prompt without BOM to stdin and close
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$stdinWriter = New-Object System.IO.StreamWriter($proc.StandardInput.BaseStream, $utf8NoBom)
$stdinWriter.Write($Prompt)
$stdinWriter.Flush()
$stdinWriter.Close()

# Read stderr asynchronously to prevent pipe deadlocks
$stderrTask = $proc.StandardError.ReadToEndAsync()

$rawLines = New-Object System.Collections.Generic.List[string]
$detectedSessionId = $SessionId
$finalText = ''
$finalReason = ''
$toolCalls = New-Object System.Collections.Generic.List[string]
$totalInput = 0
$totalOutput = 0
$totalCacheRead = 0

while (-not $proc.StandardOutput.EndOfStream) {
    $line = $proc.StandardOutput.ReadLine()
    if ($null -eq $line) { break }
    $rawLines.Add($line)

    if ($line.TrimStart().StartsWith('{')) {
        try {
            $evt = $line | ConvertFrom-Json
            switch ($evt.type) {
                'session' {
                    if ($evt.sessionId) { $detectedSessionId = $evt.sessionId }
                }
                'tool_call' {
                    if ($evt.tool) { $toolCalls.Add($evt.tool) }
                }
                'status' {
                    if ($evt.phase -eq 'step_end' -and $evt.usage) {
                        if ($evt.usage.inputTokens) { $totalInput += [int]$evt.usage.inputTokens }
                        if ($evt.usage.outputTokens) { $totalOutput += [int]$evt.usage.outputTokens }
                        if ($evt.usage.cacheReadTokens) { $totalCacheRead += [int]$evt.usage.cacheReadTokens }
                    }
                }
                'final' {
                    if ($evt.sessionId) { $detectedSessionId = $evt.sessionId }
                    if ($evt.text) { $finalText = $evt.text }
                    if ($evt.reason -and $evt.reason.kind) { $finalReason = $evt.reason.kind }
                }
            }
        } catch {
            # Ignore malformed JSON lines
        }
    }
}

$proc.WaitForExit()
$stderrText = $stderrTask.GetAwaiter().GetResult()
$exitCode = $proc.ExitCode

if (-not [string]::IsNullOrWhiteSpace($LogFile)) {
    $logDir = Split-Path -Parent $LogFile
    if ($logDir -and -not (Test-Path -LiteralPath $logDir)) {
        New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    }
    [System.IO.File]::WriteAllLines($LogFile, $rawLines, $utf8NoBom)
}

Write-Output "=== DSH RESULT ==="
Write-Output "ExitCode: $exitCode"
Write-Output "SessionId: $detectedSessionId"
Write-Output "Reason: $finalReason"
Write-Output "ToolCalls ($($toolCalls.Count)): $($toolCalls -join ', ')"
Write-Output "Tokens: input=$totalInput output=$totalOutput cacheRead=$totalCacheRead"
Write-Output "=== FINAL RESPONSE ==="
Write-Output $finalText

if ($exitCode -ne 0 -and -not [string]::IsNullOrWhiteSpace($stderrText)) {
    Write-Output "=== STDERR ==="
    Write-Output $stderrText
}

exit $exitCode
