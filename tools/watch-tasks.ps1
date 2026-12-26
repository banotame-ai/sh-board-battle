#Requires -Version 5.1
<#
.SYNOPSIS
  한 실장 후임 자동워커 - TASK.md 새 발주서를 감시해 Claude Code CLI로 처리한다.

.DESCRIPTION
  C:\pickle-junior\* 저장소를 60초마다 돌면서:
    1) git fetch origin main
    2) origin/main 의 TASK.md 최신 커밋 해시를 확인
    3) 로컬 .claude-done-hash 와 다르면 새 발주서로 인식
    4) git checkout -B "claude/task-<짧은해시>" origin/main  (main 에는 절대 push 안 함)
    5) claude -p "..." --model <모델> --allowedTools "Bash,Read,Edit,Write,Glob,Grep" 실행
    6) 새 커밋이 생겼으면 git push -u origin "claude/task-<짧은해시>"
       성공하면 .claude-done-hash 갱신
    7) 모든 기록은 C:\pickle-junior\worker.log 에 날짜/시각과 함께 남김

.PARAMETER Root
  저장소들이 있는 작업 폴더. 기본값 C:\pickle-junior

.PARAMETER IntervalSeconds
  감시 간격(초). 기본값 60

.PARAMETER TimeoutMinutes
  claude 1회 실행 제한 시간(분). 기본값 60. 넘으면 중단하고 커밋된 게 있으면 push만 한다.

.PARAMETER Owner
  GitHub 소유자. 기본값 banotame-ai (로그 URL 표시용)

.PARAMETER Model
  claude -p 에 넘길 모델(--model 값). 기본값 opus. 빈 문자열이면 --model 을 넘기지 않고 CLI 기본 모델을 사용한다.

.PARAMETER Once
  한 번만 훑고 종료한다 (확인/테스트용).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\pickle-junior\watch-tasks.ps1
#>
[CmdletBinding()]
param(
    [string]$Root = 'C:\pickle-junior',
    [int]$IntervalSeconds = 60,
    [double]$TimeoutMinutes = 60,
    [string]$Owner = 'banotame-ai',
    [string]$Model = 'opus',
    [string]$Repos = '',
    [string]$WorkerName = '',
    [switch]$Once
)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
try { $OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$script:WorkerSuffix = if ([string]::IsNullOrWhiteSpace($WorkerName)) { '' } else { '-' + ($WorkerName.Trim() -replace '[^A-Za-z0-9_-]', '_') }
$script:LogPath = Join-Path $Root ("worker$($script:WorkerSuffix).log")
$script:LogsDir = Join-Path $Root 'logs'
$script:Prompt = 'CLAUDE.md와 TASK.md를 읽고 요구사항을 끝까지 구현·검증한 뒤 변경사항을 커밋해 주세요.'
$script:AllowedTools = 'Bash,Read,Edit,Write,Glob,Grep'
$script:RepoStates = @{}
$script:Utf8Bom = New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $true
$script:Utf8NoBom = New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $false

# ---------------------------------------------------------------------------
# 로그
# ---------------------------------------------------------------------------
function Write-Log {
    param(
        [string]$Message,
        [ValidateSet('INFO', 'OK', 'WARN', 'ERROR')]
        [string]$Level = 'INFO'
    )
    $stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    $line = "[$stamp] [$Level] $Message"

    try {
        if (-not (Test-Path -LiteralPath $Root)) { New-Item -ItemType Directory -Path $Root -Force | Out-Null }
        if (Test-Path -LiteralPath $script:LogPath) {
            $info = Get-Item -LiteralPath $script:LogPath -ErrorAction SilentlyContinue
            if ($info -and $info.Length -gt 5MB) {
                $backup = $script:LogPath + '.1'
                if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue }
                Move-Item -LiteralPath $script:LogPath -Destination $backup -Force -ErrorAction SilentlyContinue
            }
        }
        [System.IO.File]::AppendAllText($script:LogPath, $line + [Environment]::NewLine, $script:Utf8Bom)
    } catch { }

    switch ($Level) {
        'OK'    { Write-Host $line -ForegroundColor Green }
        'WARN'  { Write-Host $line -ForegroundColor Yellow }
        'ERROR' { Write-Host $line -ForegroundColor Red }
        default { Write-Host $line }
    }
}

function Set-RepoState {
    # 같은 상태를 60초마다 반복 기록하지 않도록 상태가 바뀔 때만 $true 를 돌려준다.
    param([string]$Key, [string]$State)
    $previous = $null
    if ($script:RepoStates.ContainsKey($Key)) { $previous = $script:RepoStates[$Key] }
    if ($previous -eq $State) { return $false }
    $script:RepoStates[$Key] = $State
    return $true
}

# ---------------------------------------------------------------------------
# 공통 도우미
# ---------------------------------------------------------------------------
function Update-SessionPath {
    if ($env:OS -ne 'Windows_NT') { return }
    try {
        $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
        $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
        $parts = @()
        if ($machinePath) { $parts += $machinePath }
        if ($userPath) { $parts += $userPath }
        if ($parts.Count -gt 0) { $env:Path = ($parts -join ';') }
    } catch { }
}

function Find-Claude {
    $cmd = Get-Command -Name 'claude' -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { return $cmd.Source }

    $candidates = @()
    if ($env:USERPROFILE) {
        $candidates += (Join-Path (Join-Path $env:USERPROFILE '.local') 'bin\claude.exe')
        $candidates += (Join-Path (Join-Path $env:USERPROFILE '.local') 'bin\claude.cmd')
    }
    if ($env:APPDATA) { $candidates += (Join-Path $env:APPDATA 'npm\claude.cmd') }
    if ($env:LOCALAPPDATA) { $candidates += (Join-Path (Join-Path $env:LOCALAPPDATA 'Programs') 'claude\claude.exe') }
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return $null
}

function Read-FirstLine {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try {
        $text = [System.IO.File]::ReadAllText($Path)
        if (-not $text) { return '' }
        $first = ($text -split '\r?\n')[0]
        return $first.Trim()
    } catch {
        return ''
    }
}

function Write-TextFile {
    param([string]$Path, [string]$Text)
    try {
        [System.IO.File]::WriteAllText($Path, $Text, $script:Utf8NoBom)
    } catch { }
}

function Invoke-Git {
    param(
        [string]$RepoPath,
        [string[]]$GitArgs
    )
    $lines = @(& git -C $RepoPath @GitArgs 2>&1)
    $code = $LASTEXITCODE
    $text = ''
    if ($lines.Count -gt 0) {
        $text = (($lines | ForEach-Object { $_.ToString() }) -join "`n").Trim()
    }
    return [pscustomobject]@{
        ExitCode = $code
        Output   = $text
    }
}

function Add-GitExclude {
    # 워커 상태 파일이 실수로 커밋되지 않도록 .git\info\exclude 에 추가한다.
    param([string]$RepoPath)
    try {
        $gitDir = Join-Path $RepoPath '.git'
        $infoDir = Join-Path $gitDir 'info'
        if (-not (Test-Path -LiteralPath $infoDir)) { New-Item -ItemType Directory -Path $infoDir -Force | Out-Null }
        $exclude = Join-Path $infoDir 'exclude'
        $existing = ''
        if (Test-Path -LiteralPath $exclude) { $existing = [System.IO.File]::ReadAllText($exclude) }
        $wanted = @('.claude-done-hash', '.claude-failed-hash')
        $toAdd = @()
        foreach ($w in $wanted) {
            if ($existing -notmatch ('(?m)^' + [regex]::Escape($w) + '\s*$')) { $toAdd += $w }
        }
        if ($toAdd.Count -gt 0) {
            $append = ''
            if ($existing.Length -gt 0 -and -not $existing.EndsWith("`n")) { $append += [Environment]::NewLine }
            $append += ($toAdd -join [Environment]::NewLine) + [Environment]::NewLine
            [System.IO.File]::AppendAllText($exclude, $append, $script:Utf8NoBom)
        }
    } catch { }
}

function Test-ClaudeAuthProblem {
    # claude auth status: 로그인되어 있으면 종료 코드 0, 아니면 1.
    # 'auth' 명령이 없는 옛 버전이면 판단을 보류하고 그냥 실행하게 둔다.
    param([string]$ClaudeExe)
    try {
        $out = (& $ClaudeExe auth status 2>&1 | Out-String)
        $code = $LASTEXITCODE
    } catch {
        return $false
    }
    if ($code -eq 0) { return $false }
    if ($out -match '(?i)unknown command|unrecognized|is not recognized|no such file|unexpected argument|invalid subcommand') { return $false }
    if ($out -match '(?i)"loggedIn"\s*:\s*true') { return $false }
    return $true
}

# ---------------------------------------------------------------------------
# Claude Code 실행
# ---------------------------------------------------------------------------
function Invoke-ClaudeTask {
    param(
        [string]$RepoPath,
        [string]$RepoName,
        [string]$ClaudeExe,
        [string]$Branch,
        [string]$ShortSha
    )

    if (-not (Test-Path -LiteralPath $script:LogsDir)) { New-Item -ItemType Directory -Path $script:LogsDir -Force | Out-Null }
    $stamp = (Get-Date).ToString('yyyyMMdd-HHmmss')
    $outFile = Join-Path $script:LogsDir ("{0}-{1}-{2}.log" -f $RepoName, $ShortSha, $stamp)

    $argLine = '-p "' + $script:Prompt + '" --allowedTools "' + $script:AllowedTools + '" --permission-mode acceptEdits'
    if (-not [string]::IsNullOrWhiteSpace($Model)) {
        $argLine += ' --model "' + $Model.Trim() + '"'
    }

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $lowerExe = $ClaudeExe.ToLower()
    if ($lowerExe.EndsWith('.cmd') -or $lowerExe.EndsWith('.bat')) {
        $comspec = $env:ComSpec
        if (-not $comspec) { $comspec = 'cmd.exe' }
        $psi.FileName = $comspec
        $psi.Arguments = '/d /s /c ""' + $ClaudeExe + '" ' + $argLine + '"'
    } else {
        $psi.FileName = $ClaudeExe
        $psi.Arguments = $argLine
    }
    $psi.WorkingDirectory = $RepoPath
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    try {
        $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
        $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
    } catch { }

    $startTime = Get-Date
    $timedOut = $false
    $exitCode = -1
    $stdout = ''
    $stderr = ''
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    try {
        [void]$proc.Start()
        # 숨은 창에서도 claude -p 가 표준 입력을 기다리며 멈추지 않도록 바로 닫는다.
        try { $proc.StandardInput.Close() } catch { }
        $outTask = $proc.StandardOutput.ReadToEndAsync()
        $errTask = $proc.StandardError.ReadToEndAsync()
        $timeoutMs = [int]($TimeoutMinutes * 60 * 1000)
        if ($timeoutMs -lt 1000) { $timeoutMs = 1000 }
        if ($proc.WaitForExit($timeoutMs)) {
            [void]$proc.WaitForExit()
        } else {
            $timedOut = $true
            try {
                if ($env:OS -eq 'Windows_NT') { & taskkill /PID $proc.Id /T /F 2>&1 | Out-Null }
            } catch { }
            try { if (-not $proc.HasExited) { $proc.Kill() } } catch { }
            try { [void]$proc.WaitForExit(5000) } catch { }
        }
        try { if ($outTask.Wait(5000)) { $stdout = $outTask.Result } } catch { }
        try { if ($errTask.Wait(5000)) { $stderr = $errTask.Result } } catch { }
        if (-not $timedOut) { $exitCode = $proc.ExitCode }
    } catch {
        $stderr = 'claude 실행 오류: ' + $_.Exception.Message
    } finally {
        try { $proc.Dispose() } catch { }
    }
    $elapsed = [int]((Get-Date) - $startTime).TotalSeconds

    $logLines = @()
    $logLines += '[{0}] {1} / {2}' -f (Get-Date).ToString('yyyy-MM-dd HH:mm:ss'), $RepoName, $Branch
    $logLines += '명령: "{0}" {1}' -f $ClaudeExe, $argLine
    $logLines += '종료 코드: {0} / 경과: {1}초 / 시간 초과: {2}' -f $exitCode, $elapsed, $timedOut
    $logLines += '--- stdout ---'
    $logLines += $stdout
    $logLines += '--- stderr ---'
    $logLines += $stderr
    Write-TextFile -Path $outFile -Text ($logLines -join [Environment]::NewLine)

    return [pscustomobject]@{
        ExitCode       = $exitCode
        TimedOut       = $timedOut
        ElapsedSeconds = $elapsed
        Output         = $stdout
        ErrorText      = $stderr
        OutputFile     = $outFile
    }
}

# ---------------------------------------------------------------------------
# 브랜치 push
# ---------------------------------------------------------------------------
function Push-TaskBranch {
    param(
        [string]$RepoPath,
        [string]$RepoName,
        [string]$Branch,
        [string]$Hash,
        [string]$DoneFile,
        [int]$CommitCount
    )

    # 안전장치: main/master 는 절대 push 하지 않는다.
    if ($Branch -eq 'main' -or $Branch -eq 'master' -or $Branch -notmatch '^claude/task-[0-9a-fA-F]{7}$') {
        Write-Log "[$RepoName] 안전장치 발동: 허용되지 않은 브랜치 이름이라 push하지 않습니다 ($Branch)." 'ERROR'
        return $false
    }

    $push = Invoke-Git -RepoPath $RepoPath -GitArgs @('push', '-u', 'origin', $Branch)
    if ($push.ExitCode -ne 0) {
        if (Set-RepoState -Key "$RepoName|push" -State "error:$($push.ExitCode)") {
            Write-Log "[$RepoName] push 실패 (코드 $($push.ExitCode)). 로컬 브랜치 $Branch 에 커밋 ${CommitCount}개가 남아 있고 다음 주기에 다시 시도합니다. $($push.Output)" 'ERROR'
        }
        return $false
    }

    [void](Set-RepoState -Key "$RepoName|push" -State 'ok')
    Write-TextFile -Path $DoneFile -Text ($Hash + [Environment]::NewLine)
    $url = "https://github.com/$Owner/$RepoName/tree/$Branch"
    Write-Log "[$RepoName] 완료! 커밋 ${CommitCount}개를 $Branch 브랜치로 GitHub에 올렸습니다. 한 실장 검수 대기 → $url" 'OK'
    return $true
}

# ---------------------------------------------------------------------------
# 저장소 1개 점검
# ---------------------------------------------------------------------------
function Invoke-RepoTick {
    param(
        [string]$RepoPath,
        [string]$RepoName
    )

    Add-GitExclude -RepoPath $RepoPath

    # 1) 최신 main 가져오기
    $fetch = Invoke-Git -RepoPath $RepoPath -GitArgs @('fetch', 'origin', 'main', '--quiet')
    if ($fetch.ExitCode -ne 0) {
        if (Set-RepoState -Key "$RepoName|fetch" -State "error:$($fetch.ExitCode)") {
            Write-Log "[$RepoName] git fetch origin main 실패 (코드 $($fetch.ExitCode)). 네트워크와 GitHub 로그인 상태를 확인하세요. $($fetch.Output)" 'WARN'
        }
        return
    }
    [void](Set-RepoState -Key "$RepoName|fetch" -State 'ok')

    # 2) origin/main 의 TASK.md 최신 커밋 해시
    $hashRes = Invoke-Git -RepoPath $RepoPath -GitArgs @('log', '-n', '1', '--format=%H', 'origin/main', '--', 'TASK.md')
    $hash = $hashRes.Output.Trim()
    if ($hashRes.ExitCode -ne 0 -or $hash -notmatch '^[0-9a-fA-F]{40}$') {
        if (Set-RepoState -Key "$RepoName|task" -State 'no-task') {
            Write-Log "[$RepoName] origin/main에 TASK.md가 아직 없습니다. 발주서가 올라오면 자동으로 시작합니다."
        }
        return
    }

    $shortSha = $hash.Substring(0, 7)
    $branch = "claude/task-$shortSha"
    $doneFile = Join-Path $RepoPath '.claude-done-hash'
    $failedFile = Join-Path $RepoPath '.claude-failed-hash'
    $doneHash = Read-FirstLine -Path $doneFile

    # 3) 이미 처리한 발주서인가?
    if ($doneHash -eq $hash) {
        if (Set-RepoState -Key "$RepoName|task" -State "done:$hash") {
            Write-Log "[$RepoName] 대기 중 - 이미 처리한 발주서입니다 ($shortSha)."
        }
        return
    }

    # 실패로 기록된 발주서는 자동 재시도하지 않는다 (토큰/실행 낭비 방지).
    $failedHash = Read-FirstLine -Path $failedFile
    if ($failedHash -eq $hash) {
        if (Set-RepoState -Key "$RepoName|task" -State "failed:$hash") {
            Write-Log "[$RepoName] 발주서 $shortSha 는 이전 실행에서 커밋 없이 끝나 자동 재시도를 멈췄습니다. 다시 시도하려면 $failedFile 파일을 지우세요." 'WARN'
        }
        return
    }

    if (Set-RepoState -Key "$RepoName|task" -State "new:$hash") {
        Write-Log "[$RepoName] 새 발주서 감지! TASK.md 커밋 $shortSha → 브랜치 $branch 에서 작업을 시작합니다." 'OK'
    }

    # 4) GitHub에 같은 브랜치가 이미 있으면 완료 처리 (지난 실행이 push 직후 기록 전에 끊긴 경우)
    $remoteRes = Invoke-Git -RepoPath $RepoPath -GitArgs @('ls-remote', '--heads', 'origin', "refs/heads/$branch")
    if ($remoteRes.ExitCode -eq 0 -and $remoteRes.Output -match [regex]::Escape("refs/heads/$branch")) {
        Write-TextFile -Path $doneFile -Text ($hash + [Environment]::NewLine)
        [void](Set-RepoState -Key "$RepoName|task" -State "done:$hash")
        Write-Log "[$RepoName] GitHub에 $branch 브랜치가 이미 올라가 있어 완료 처리했습니다. (한 실장 검수 대기)" 'OK'
        return
    }

    # 5) 로컬에 아직 push되지 않은 커밋이 있는 같은 브랜치가 있으면 Claude를 다시 돌리지 않고 push만 재시도
    $branchRef = "refs/heads/$branch"
    $localRef = Invoke-Git -RepoPath $RepoPath -GitArgs @('show-ref', '--verify', '--quiet', $branchRef)
    if ($localRef.ExitCode -eq 0) {
        $aheadRes = Invoke-Git -RepoPath $RepoPath -GitArgs @('rev-list', '--count', "origin/main..$branchRef")
        $aheadCount = 0
        if ($aheadRes.ExitCode -eq 0) {
            try { $aheadCount = [int]$aheadRes.Output.Trim() } catch { $aheadCount = 0 }
        }
        if ($aheadCount -gt 0) {
            if (Set-RepoState -Key "$RepoName|push" -State "retry:$hash") {
                Write-Log "[$RepoName] 로컬 브랜치 $branch 에 아직 push되지 않은 커밋 ${aheadCount}개가 있어 push를 다시 시도합니다." 'WARN'
            }
            $pushed = Push-TaskBranch -RepoPath $RepoPath -RepoName $RepoName -Branch $branch -Hash $hash -DoneFile $doneFile -CommitCount $aheadCount
            if ($pushed) { [void](Set-RepoState -Key "$RepoName|task" -State "done:$hash") }
            return
        }
    }

    # 6) 작업 트리가 지저분하면 stash에 보관 (지난 실패 실행의 미커밋 변경 보존)
    $statusRes = Invoke-Git -RepoPath $RepoPath -GitArgs @('status', '--porcelain')
    if ($statusRes.ExitCode -eq 0 -and $statusRes.Output.Trim().Length -gt 0) {
        $stashMsg = 'pickle-junior autosave ' + (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
        [void](Invoke-Git -RepoPath $RepoPath -GitArgs @('stash', 'push', '--include-untracked', '-m', $stashMsg))
        Write-Log "[$RepoName] 커밋되지 않은 변경이 있어 stash에 보관했습니다 ($stashMsg)." 'WARN'
    }

    # 7) 새 작업 브랜치 (origin/main 에서 시작, main 에는 직접 커밋/푸시하지 않음)
    $checkout = Invoke-Git -RepoPath $RepoPath -GitArgs @('checkout', '-B', $branch, 'origin/main')
    if ($checkout.ExitCode -ne 0) {
        if (Set-RepoState -Key "$RepoName|checkout" -State "error:$hash`:$($checkout.ExitCode)") {
            Write-Log "[$RepoName] 브랜치 $branch 생성/전환 실패 (코드 $($checkout.ExitCode)): $($checkout.Output)" 'ERROR'
        }
        return
    }
    [void](Set-RepoState -Key "$RepoName|checkout" -State 'ok')

    $current = Invoke-Git -RepoPath $RepoPath -GitArgs @('rev-parse', '--abbrev-ref', 'HEAD')
    if ($current.Output.Trim() -ne $branch) {
        if (Set-RepoState -Key "$RepoName|checkout" -State "wrong:$hash") {
            Write-Log "[$RepoName] 현재 브랜치가 $branch 가 아니라 '$($current.Output.Trim())' 입니다. 안전을 위해 중단합니다." 'ERROR'
        }
        return
    }

    # 8) claude 실행 파일과 로그인 상태 확인
    $claude = Find-Claude
    if (-not $claude) {
        if (Set-RepoState -Key "$RepoName|claude" -State 'missing') {
            Write-Log "[$RepoName] claude 실행 파일을 찾을 수 없습니다. setup-windows.ps1 을 먼저 실행한 뒤 새 PowerShell 창에서 다시 시작하세요." 'ERROR'
        }
        return
    }
    [void](Set-RepoState -Key "$RepoName|claude" -State 'ok')

    if (Test-ClaudeAuthProblem -ClaudeExe $claude) {
        if (Set-RepoState -Key "$RepoName|auth" -State 'need-login') {
            Write-Log "[$RepoName] Claude 로그인이 필요합니다. PowerShell에서 'claude auth login' 을 실행해 로그인하면 다음 주기에 자동으로 다시 시작합니다." 'WARN'
        }
        return
    }
    [void](Set-RepoState -Key "$RepoName|auth" -State 'ok')

    # 9) Claude Code 실행
    $modelLabel = 'CLI 기본값'
    if (-not [string]::IsNullOrWhiteSpace($Model)) { $modelLabel = $Model.Trim() }
    Write-Log "[$RepoName] Claude Code 작업 시작 ($branch, 모델: $modelLabel, 최대 ${TimeoutMinutes}분)..."
    $run = Invoke-ClaudeTask -RepoPath $RepoPath -RepoName $RepoName -ClaudeExe $claude -Branch $branch -ShortSha $shortSha

    if ($run.TimedOut) {
        Write-Log "[$RepoName] Claude 실행이 제한 시간(${TimeoutMinutes}분, $($run.ElapsedSeconds)초 경과)을 넘어 중단되었습니다. 전체 출력: $($run.OutputFile)" 'WARN'
    } else {
        Write-Log "[$RepoName] Claude 실행 종료 - 종료 코드 $($run.ExitCode), $($run.ElapsedSeconds)초. 전체 출력: $($run.OutputFile)"
    }

    # 10) 새 커밋 확인
    $aheadRes = Invoke-Git -RepoPath $RepoPath -GitArgs @('rev-list', '--count', 'origin/main..HEAD')
    $ahead = 0
    if ($aheadRes.ExitCode -eq 0) {
        try { $ahead = [int]$aheadRes.Output.Trim() } catch { $ahead = 0 }
    }

    if ($ahead -le 0) {
        $combined = "$($run.Output)`n$($run.ErrorText)"
        if ($combined -match '(?i)not logged in|please log in|login required|login expired|run /login|authentication_error|oauth token|invalid api key') {
            if (Set-RepoState -Key "$RepoName|auth" -State 'need-login') {
                Write-Log "[$RepoName] Claude 로그인이 만료된 것 같습니다. PowerShell에서 'claude auth login' 후 다음 주기에 자동으로 다시 시도됩니다. $($run.OutputFile)" 'WARN'
            }
            return
        }

        Write-TextFile -Path $failedFile -Text ($hash + [Environment]::NewLine)
        [void](Set-RepoState -Key "$RepoName|task" -State "failed:$hash")
        if (Set-RepoState -Key "$RepoName|run" -State "nocommit:$hash") {
            Write-Log "[$RepoName] Claude 실행 후 새 커밋이 없어 이번 발주서를 실패로 기록했습니다 (.claude-failed-hash). 같은 발주서는 자동 재시도하지 않습니다. 다시 시도하려면 $failedFile 파일을 지우세요. 자세한 출력: $($run.OutputFile)" 'ERROR'
        }
        return
    }

    # 11) 브랜치 push + .claude-done-hash 갱신
    $pushed = Push-TaskBranch -RepoPath $RepoPath -RepoName $RepoName -Branch $branch -Hash $hash -DoneFile $doneFile -CommitCount $ahead
    if ($pushed) { [void](Set-RepoState -Key "$RepoName|task" -State "done:$hash") }
}

# ---------------------------------------------------------------------------
# 감시 루프
# ---------------------------------------------------------------------------
function Get-RepoDirectories {
    $list = @()
    if (Test-Path -LiteralPath $Root) {
        $dirs = @(Get-ChildItem -LiteralPath $Root -Directory -ErrorAction SilentlyContinue)
        $allow = @()
        if (-not [string]::IsNullOrWhiteSpace($Repos)) {
            $allow = @($Repos -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        }
        foreach ($d in $dirs) {
            if ($allow.Count -gt 0 -and ($allow -notcontains $d.Name)) { continue }
            if (Test-Path -LiteralPath (Join-Path $d.FullName '.git')) { $list += $d }
        }
    }
    return $list
}

function Start-Worker {
    if (-not (Test-Path -LiteralPath $Root)) { New-Item -ItemType Directory -Path $Root -Force | Out-Null }
    if (-not (Test-Path -LiteralPath $script:LogsDir)) { New-Item -ItemType Directory -Path $script:LogsDir -Force | Out-Null }

    # 같은 PC에서 워커 창이 두 개 떠서 같은 발주서를 두 번 실행하지 않도록 단일 실행 잠금
    $mutex = $null
    $ownsMutex = $false
    try {
        $mutex = New-Object System.Threading.Mutex($false, "Local\pickle-junior-watcher$($script:WorkerSuffix)")
        try { $ownsMutex = $mutex.WaitOne(0) }
        catch [System.Threading.AbandonedMutexException] { $ownsMutex = $true }
    } catch {
        $mutex = $null
    }
    if ($mutex -and -not $ownsMutex) {
        Write-Log '이미 다른 자동워커가 실행 중입니다. 이 창은 종료합니다.' 'WARN'
        $mutex.Dispose()
        return
    }

    $modelLabel = 'CLI 기본값'
    if (-not [string]::IsNullOrWhiteSpace($Model)) { $modelLabel = $Model.Trim() }
    $scopeLabel = if ([string]::IsNullOrWhiteSpace($Repos)) { '전체' } else { $Repos }
    Write-Log "자동워커 시작$($script:WorkerSuffix) - 감시 폴더: $Root / 대상: $scopeLabel / 간격: ${IntervalSeconds}초 / 1회 제한 시간: ${TimeoutMinutes}분 / 모델: $modelLabel / PID: $PID" 'OK'
    Write-Log '안전장치: main 브랜치에는 절대 push하지 않습니다. 작업 결과는 claude/task-<해시> 브랜치로만 올라갑니다.'

    try {
        while ($true) {
            Update-SessionPath
            $repos = @(Get-RepoDirectories)
            if ($repos.Count -eq 0) {
                if (Set-RepoState -Key '__root__|empty' -State 'yes') {
                    Write-Log "[$Root] 에 git 저장소가 없습니다. setup-windows.ps1 로 저장소를 먼저 받아 두세요." 'WARN'
                }
            } else {
                [void](Set-RepoState -Key '__root__|empty' -State 'no')
                foreach ($repoDir in $repos) {
                    try {
                        Invoke-RepoTick -RepoPath $repoDir.FullName -RepoName $repoDir.Name
                    } catch {
                        Write-Log "[$($repoDir.Name)] 처리 중 예외: $($_.Exception.Message)" 'ERROR'
                    }
                }
            }

            if ($Once) { break }
            Start-Sleep -Seconds $IntervalSeconds
        }
    } finally {
        if ($ownsMutex -and $mutex) { try { $mutex.ReleaseMutex() } catch { } }
        if ($mutex) { try { $mutex.Dispose() } catch { } }
        Write-Log '자동워커 종료'
    }
}

Start-Worker
