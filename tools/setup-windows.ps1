#Requires -Version 5.1
<#
.SYNOPSIS
  한 실장 후임(Claude Code CLI 자동워커) 1회 설치 스크립트 - Windows 10/11용

.DESCRIPTION
  창한님의 윈도우 PC에서 Claude Max 구독으로 클로드 코드 CLI를
  '한 실장 후임' 자동워커로 돌리기 위한 1회 설치 스크립트입니다.

  하는 일
   1) winget 으로 Git, GitHub CLI, Node.js LTS 설치 (없을 때만)
   2) Claude Code CLI 공식 설치 (irm https://claude.ai/install.ps1 | iex, 실패 시 npm 설치)
   3) 작업 폴더 C:\pickle-junior 만들기
   4) GitHub 로그인 (gh auth login, 필요할 때만) + git 작성자 설정
   5) banotame-ai 저장소 3개 복제
   6) Claude Max 계정 1회 로그인 (claude auth login)

.PARAMETER Root
  작업 폴더. 기본값 C:\pickle-junior

.PARAMETER Owner
  GitHub 소유자(조직/계정). 기본값 banotame-ai

.PARAMETER NoLaunchClaude
  Claude 로그인 단계를 건너뜁니다 (나중에 직접 'claude auth login' 실행).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\pickle-junior\setup-windows.ps1
#>
[CmdletBinding()]
param(
    [string]$Root = 'C:\pickle-junior',
    [string]$Owner = 'banotame-ai',
    [string[]]$Repos = @('sh-board-battle', 'sh-baduk', 'Police-Thief-Escape'),
    [switch]$NoLaunchClaude
)

$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
try { $OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$script:FailureCount = 0

# ---------------------------------------------------------------------------
# 출력 도우미
# ---------------------------------------------------------------------------
function Write-Step {
    param([string]$Number, [string]$Title)
    Write-Host ''
    Write-Host ('-' * 66) -ForegroundColor DarkGray
    Write-Host ("  [$Number] " + $Title) -ForegroundColor Cyan
    Write-Host ('-' * 66) -ForegroundColor DarkGray
}
function Write-Info { param([string]$Text) Write-Host ('  ' + $Text) }
function Write-Ok   { param([string]$Text) Write-Host ('  [OK] ' + $Text) -ForegroundColor Green }
function Write-Warn { param([string]$Text) Write-Host ('  [!]  ' + $Text) -ForegroundColor Yellow }
function Write-Err  { param([string]$Text) Write-Host ('  [X]  ' + $Text) -ForegroundColor Red }

# ---------------------------------------------------------------------------
# 공통 도우미
# ---------------------------------------------------------------------------
function Test-CommandExists {
    param([string]$Name)
    return ($null -ne (Get-Command -Name $Name -ErrorAction SilentlyContinue))
}

function Update-SessionPath {
    # 새로 설치한 프로그램이 지금 창에서도 바로 잡히도록 PATH를 다시 읽는다.
    if ($env:OS -ne 'Windows_NT') { return }
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $parts = @()
    if ($machinePath) { $parts += $machinePath }
    if ($userPath) { $parts += $userPath }
    if ($parts.Count -gt 0) { $env:Path = ($parts -join ';') }
}

function Add-UserPath {
    # 폴더를 사용자 PATH(레지스트리)와 현재 창 PATH에 추가한다(중복 방지).
    # HKCU\Environment 의 원래 값 종류(REG_EXPAND_SZ 등)를 유지해서
    # %USERPROFILE% 같은 변수 표기가 깨지지 않게 레지스트리를 직접 다룬다.
    param([string]$Directory)
    if ($env:OS -ne 'Windows_NT') { return }
    if (-not $Directory) { return }
    $Directory = $Directory.TrimEnd('\')
    if (-not (Test-Path -LiteralPath $Directory)) { return }

    try {
        $envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        if ($envKey) {
            try {
                $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
                try { $kind = $envKey.GetValueKind('Path') } catch { }
                $rawObj = $envKey.GetValue('Path', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
                if ($null -eq $rawObj) { $rawObj = '' }
                $rawText = [string]$rawObj

                $found = $false
                foreach ($item in ($rawText -split ';')) {
                    $t = $item.Trim()
                    if (-not $t) { continue }
                    if ($t.TrimEnd('\') -ieq $Directory) { $found = $true }
                    try {
                        if ([Environment]::ExpandEnvironmentVariables($t).TrimEnd('\') -ieq $Directory) { $found = $true }
                    } catch { }
                }
                if (-not $found) {
                    $newRaw = $rawText.TrimEnd(';')
                    if ($newRaw) { $newRaw = $newRaw + ';' + $Directory } else { $newRaw = $Directory }
                    if ($kind -ne [Microsoft.Win32.RegistryValueKind]::ExpandString -and $kind -ne [Microsoft.Win32.RegistryValueKind]::String) {
                        $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
                    }
                    $envKey.SetValue('Path', $newRaw, $kind)
                    Write-Info "사용자 PATH에 추가: $Directory"
                }
            } finally {
                $envKey.Close()
            }
        }
    } catch {
        Write-Warn "사용자 PATH 저장 실패: $($_.Exception.Message)"
    }

    $sessionItems = @()
    foreach ($item in ($env:Path -split ';')) {
        if ($item -and $item.Trim()) { $sessionItems += $item.Trim() }
    }
    $inSession = $false
    foreach ($item in $sessionItems) {
        if ($item.TrimEnd('\') -ieq $Directory) { $inSession = $true }
    }
    if (-not $inSession) { $env:Path = (($sessionItems + $Directory) -join ';') }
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

function Test-ClaudeLogin {
    param([string]$ClaudeExe)
    if (-not $ClaudeExe) { return $false }
    try {
        & $ClaudeExe auth status 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

# ---------------------------------------------------------------------------
# 1) winget 도구 설치
# ---------------------------------------------------------------------------
function Install-WithWinget {
    param([string]$Id, [string]$DisplayName)

    if (-not (Test-CommandExists 'winget')) {
        Write-Err "winget(앱 설치 관리자)이 없어 $DisplayName 을(를) 자동 설치하지 못했습니다."
        Write-Info "Microsoft Store에서 '앱 설치 관리자(App Installer)'를 설치하거나 https://aka.ms/getwinget 에서 winget을 설치한 뒤 다시 실행하세요."
        return $false
    }

    Write-Info "$DisplayName ($Id) 설치 중... 몇 분 걸릴 수 있습니다. 권한(UAC) 창이 뜨면 '예'를 누르세요."
    & winget install --id $Id --exact --source winget --silent --accept-source-agreements --accept-package-agreements
    $code = $LASTEXITCODE
    Update-SessionPath

    if ($code -eq 0) {
        Write-Ok "$DisplayName 설치 완료"
        return $true
    }
    Write-Warn "$DisplayName 설치 명령이 코드 $code 로 끝났습니다. 이미 설치되어 있거나 최신 버전일 수 있으니 다음 확인에서 판단합니다."
    return $false
}

function Install-PrerequisiteTools {
    Write-Step '1/6' '필수 도구 확인/설치 (Git, GitHub CLI, Node.js LTS)'

    if (-not (Test-CommandExists 'git')) {
        [void](Install-WithWinget -Id 'Git.Git' -DisplayName 'Git')
        Update-SessionPath
    }
    if (Test-CommandExists 'git') {
        try { Write-Ok ("Git 준비됨: " + ((& git --version 2>$null | Select-Object -First 1))) } catch { Write-Ok 'Git 준비됨' }
    } else {
        Write-Err 'Git 이(가) 아직 없습니다. 위 안내대로 설치한 뒤 스크립트를 다시 실행하세요.'
        $script:FailureCount++
    }

    if (-not (Test-CommandExists 'gh')) {
        [void](Install-WithWinget -Id 'GitHub.cli' -DisplayName 'GitHub CLI')
        Update-SessionPath
    }
    if (Test-CommandExists 'gh') {
        try { Write-Ok ("GitHub CLI 준비됨: " + ((& gh --version 2>$null | Select-Object -First 1))) } catch { Write-Ok 'GitHub CLI 준비됨' }
    } else {
        Write-Err 'GitHub CLI(gh)가 아직 없습니다. 설치 후 스크립트를 다시 실행하세요.'
        $script:FailureCount++
    }

    if (-not (Test-CommandExists 'node')) {
        [void](Install-WithWinget -Id 'OpenJS.NodeJS.LTS' -DisplayName 'Node.js LTS')
        Update-SessionPath
    }
    if (Test-CommandExists 'node') {
        try { Write-Ok ("Node.js 준비됨: " + ((& node --version 2>$null | Select-Object -First 1))) } catch { Write-Ok 'Node.js 준비됨' }
    } else {
        Write-Warn 'Node.js 가 아직 없습니다. (Claude Code 공식 설치에는 꼭 필요하지 않지만, npm 대체 설치를 위해 있어야 합니다.)'
    }
}

# ---------------------------------------------------------------------------
# 2) Claude Code CLI 설치
# ---------------------------------------------------------------------------
function Install-ClaudeCode {
    Write-Step '2/6' 'Claude Code CLI 설치'

    $claude = Find-Claude
    if ($claude) {
        $ver = ''
        try { $ver = (& $claude --version 2>$null | Select-Object -First 1) } catch { }
        Write-Ok "Claude Code가 이미 설치되어 있습니다: $ver ($claude)"
        return $true
    }

    Write-Info 'Claude Code 공식 설치 스크립트를 실행합니다:  irm https://claude.ai/install.ps1 | iex'
    Write-Info '(설치 중에는 화면이 조용합니다. 1~3분 정도 기다려 주세요.)'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }

    $nativeTried = $false
    try {
        $installer = Invoke-RestMethod -Uri 'https://claude.ai/install.ps1' -UseBasicParsing
        Invoke-Expression $installer
        $nativeTried = $true
    } catch {
        Write-Warn "공식 설치 스크립트 실행 실패: $($_.Exception.Message)"
    }

    if ($env:USERPROFILE) {
        Add-UserPath (Join-Path (Join-Path $env:USERPROFILE '.local') 'bin')
    }
    Update-SessionPath

    $claude = Find-Claude
    if (-not $claude -and (Test-CommandExists 'npm')) {
        Write-Info '공식 설치가 확인되지 않아 npm으로 대체 설치합니다:  npm install -g @anthropic-ai/claude-code'
        & npm install -g '@anthropic-ai/claude-code'
        if ($env:APPDATA) { Add-UserPath (Join-Path $env:APPDATA 'npm') }
        Update-SessionPath
        $claude = Find-Claude
    }

    if ($claude) {
        $ver = ''
        try { $ver = (& $claude --version 2>$null | Select-Object -First 1) } catch { }
        if ($ver) {
            Write-Ok "Claude Code 설치 완료: $ver"
            Write-Info "실행 파일: $claude"
            return $true
        }
        Write-Err "Claude Code 실행 파일은 찾았지만 실행이 되지 않습니다: $claude"
        return $false
    }

    if ($nativeTried) {
        Write-Err 'Claude Code 설치를 확인하지 못했습니다.'
    } else {
        Write-Err 'Claude Code 설치에 실패했습니다.'
    }
    Write-Info '수동 설치 방법: PowerShell에서  irm https://claude.ai/install.ps1 | iex  또는  npm install -g @anthropic-ai/claude-code'
    Write-Info '설치 후 PowerShell 창을 새로 열고 이 스크립트를 다시 실행하세요.'
    return $false
}

# ---------------------------------------------------------------------------
# 3) 작업 폴더
# ---------------------------------------------------------------------------
function Initialize-WorkFolder {
    Write-Step '3/6' "작업 폴더 만들기 ($Root)"
    try {
        New-Item -ItemType Directory -Path $Root -Force | Out-Null
        Write-Ok "작업 폴더 준비됨: $Root"
        return $true
    } catch {
        Write-Err "작업 폴더를 만들지 못했습니다: $($_.Exception.Message)"
        return $false
    }
}

# ---------------------------------------------------------------------------
# 4) GitHub 로그인
# ---------------------------------------------------------------------------
function Connect-GitHub {
    Write-Step '4/6' 'GitHub 로그인 (gh auth login)'

    if (-not (Test-CommandExists 'gh')) {
        Write-Err 'GitHub CLI(gh)가 없어 GitHub 로그인을 진행할 수 없습니다.'
        $script:FailureCount++
        return $false
    }

    & gh auth status --hostname github.com 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Ok 'GitHub에 이미 로그인되어 있습니다.'
    } else {
        Write-Info '브라우저가 열리면 GitHub 계정(banotame-ai)으로 로그인하세요.'
        Write-Info '화면에 8자리 코드가 나오면 복사해 브라우저에 붙여넣고 승인(Authorize)을 누르세요.'
        Write-Info '터미널에 질문이 나오면 Enter(기본값)를 누르면 됩니다.'
        & gh auth login --hostname github.com --git-protocol https --web
        Update-SessionPath
        & gh auth status --hostname github.com 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Ok 'GitHub 로그인 완료'
        } else {
            Write-Err 'GitHub 로그인을 확인하지 못했습니다. PowerShell에서  gh auth login  을 직접 실행해 보세요.'
            $script:FailureCount++
            return $false
        }
    }

    # git 이 GitHub 자격 증명을 쓸 수 있게 한다.
    try { & gh auth setup-git --hostname github.com 2>$null | Out-Null } catch { }

    # 커밋 작성자(git user.name/email)가 없으면 GitHub 계정 기준으로 채운다.
    $gitName = ''
    $gitEmail = ''
    try { $gitName = (& git config --global user.name 2>$null | Select-Object -First 1) } catch { }
    try { $gitEmail = (& git config --global user.email 2>$null | Select-Object -First 1) } catch { }
    $gitName = "$gitName".Trim()
    $gitEmail = "$gitEmail".Trim()

    $login = ''
    $userId = ''
    try { $login = "$(& gh api user --jq '.login' 2>$null | Select-Object -First 1)".Trim() } catch { }
    try { $userId = "$(& gh api user --jq '.id' 2>$null | Select-Object -First 1)".Trim() } catch { }

    if (-not $gitName) {
        if ($login) { $gitName = $login } else { $gitName = $Owner }
        & git config --global user.name $gitName 2>$null | Out-Null
        Write-Ok "git user.name 설정: $gitName"
    }
    if (-not $gitEmail) {
        if ($login -and $userId) { $gitEmail = "${userId}+${login}@users.noreply.github.com" }
        elseif ($login) { $gitEmail = "${login}@users.noreply.github.com" }
        else { $gitEmail = "${Owner}@users.noreply.github.com" }
        & git config --global user.email $gitEmail 2>$null | Out-Null
        Write-Ok "git user.email 설정: $gitEmail"
    }
    if ($gitName -and $gitEmail) { Write-Ok "git 작성자: $gitName <$gitEmail>" }
    return $true
}

# ---------------------------------------------------------------------------
# 5) 저장소 복제
# ---------------------------------------------------------------------------
function Get-Repositories {
    Write-Step '5/6' "저장소 3개 복제 ($Owner/*)"

    $okCount = 0
    $failCount = 0
    foreach ($repo in $Repos) {
        $target = Join-Path $Root $repo
        $gitDir = Join-Path $target '.git'

        if (Test-Path -LiteralPath $gitDir) {
            Write-Ok "이미 받아 둔 저장소: $target"
            $okCount++
            continue
        }
        if (Test-Path -LiteralPath $target) {
            $children = @(Get-ChildItem -LiteralPath $target -Force -ErrorAction SilentlyContinue)
            if ($children.Count -gt 0) {
                Write-Warn "$target 폴더가 이미 있는데 git 저장소가 아니라 건너뜁니다. (필요하면 폴더 이름을 바꾸거나 지우고 다시 실행하세요.)"
                $failCount++
                continue
            }
        }

        Write-Info "복제 중: $Owner/$repo  ->  $target"
        if (Test-CommandExists 'gh') {
            & gh repo clone "$Owner/$repo" $target
        } else {
            & git clone "https://github.com/$Owner/$repo.git" $target
        }
        if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $gitDir)) {
            Write-Ok "복제 완료: $repo"
            $okCount++
        } else {
            Write-Err "복제 실패: $Owner/$repo (인터넷 연결과 GitHub 권한/로그인을 확인하세요)"
            $failCount++
        }
    }

    Write-Host ''
    Write-Info '발주서(TASK.md) 상태:'
    foreach ($repo in $Repos) {
        $target = Join-Path $Root $repo
        $taskPath = Join-Path $target 'TASK.md'
        $claudePath = Join-Path $target 'CLAUDE.md'
        $hasTask = Test-Path -LiteralPath $taskPath
        $hasRules = Test-Path -LiteralPath $claudePath
        if ($hasTask) {
            Write-Info ("  - {0}: TASK.md 있음 / CLAUDE.md {1}" -f $repo, $(if ($hasRules) { '있음' } else { '없음' }))
        } else {
            Write-Info ("  - {0}: TASK.md 없음 (발주서가 올라오면 자동으로 작업 시작)" -f $repo)
        }
    }

    if ($failCount -gt 0) { $script:FailureCount += $failCount }
    return ($failCount -eq 0)
}

# ---------------------------------------------------------------------------
# 6) Claude Max 로그인
# ---------------------------------------------------------------------------
function Connect-ClaudeAccount {
    Write-Step '6/6' 'Claude Max 계정 로그인 (1회)'

    $claude = Find-Claude
    if (-not $claude) {
        Write-Err 'Claude Code 실행 파일을 찾지 못해 로그인을 진행할 수 없습니다.'
        $script:FailureCount++
        return $false
    }
    if ($NoLaunchClaude) {
        Write-Warn '로그인 단계를 건너뜁니다. 나중에 PowerShell에서  claude auth login  을 실행하세요.'
        return $true
    }
    if (Test-ClaudeLogin -ClaudeExe $claude) {
        Write-Ok 'Claude 계정에 이미 로그인되어 있습니다.'
        return $true
    }

    Write-Info '곧 브라우저 창이 열립니다. Claude Max 계정(예: Changhan · Max)으로 로그인하세요.'
    Write-Info '브라우저가 저절로 열리지 않으면 화면에 표시되는 주소를 복사해 브라우저에서 여세요.'
    try { & $claude auth login } catch { Write-Warn "로그인 실행 오류: $($_.Exception.Message)" }

    if (Test-ClaudeLogin -ClaudeExe $claude) {
        Write-Ok 'Claude Max 계정 로그인 완료!'
        return $true
    }

    Write-Warn '자동으로 로그인 완료를 확인하지 못했습니다.'
    Write-Info "PowerShell에서 다음 명령을 직접 실행해 로그인한 뒤, 사용법 안내의 3단계로 넘어가세요:"
    Write-Info '    claude auth login'
    Write-Info '(이 명령이 되지 않으면  claude  를 실행해 안내를 따라 로그인하세요.)'
    return $false
}

# ---------------------------------------------------------------------------
# 실행
# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '==============================================================' -ForegroundColor Cyan
Write-Host '  한 실장 후임 - 윈도우 클로드 코드 자동워커 1회 설치' -ForegroundColor Cyan
Write-Host '==============================================================' -ForegroundColor Cyan
Write-Host "  작업 폴더: $Root"
Write-Host "  GitHub: $Owner"

if ($env:OS -eq 'Windows_NT') {
    if ([Environment]::Is64BitOperatingSystem -and -not [Environment]::Is64BitProcess) {
        Write-Host ''
        Write-Err '지금 PowerShell이 32비트입니다. Claude Code는 64비트만 지원합니다.'
        Write-Info '시작 메뉴에서 "Windows PowerShell"(32비트 아님) 또는 "터미널"을 열어 다시 실행하세요.'
        exit 1
    }
    try {
        $build = [Environment]::OSVersion.Version.Build
        if ($build -lt 17763) {
            Write-Warn "Windows 빌드가 $build 입니다. Claude Code는 Windows 10 1809(빌드 17763) 이상을 권장합니다."
        }
    } catch { }
}

Install-PrerequisiteTools
$claudeOk = Install-ClaudeCode
$folderOk = Initialize-WorkFolder

$gitOk = Test-CommandExists 'git'
$ghOk = $false
if ($folderOk) {
    if (Test-CommandExists 'gh') {
        $ghOk = Connect-GitHub
        if ($gitOk -and $ghOk) {
            [void](Get-Repositories)
        } else {
            Write-Warn 'GitHub 로그인/도구 준비가 되지 않아 저장소 복제는 건너뜁니다. 문제를 해결한 뒤 스크립트를 다시 실행하세요.'
        }
    } else {
        Write-Err 'GitHub CLI(gh)가 없어 GitHub 로그인과 저장소 복제를 건너뜁니다.'
        $script:FailureCount++
    }
}

$claudeLoginProblem = $false
if ($claudeOk) {
    $loggedIn = Connect-ClaudeAccount
    if (-not $loggedIn) { $claudeLoginProblem = $true }
} else {
    $script:FailureCount++
}

Write-Host ''
Write-Host ('=' * 66) -ForegroundColor DarkGray
if ($script:FailureCount -eq 0 -and -not $claudeLoginProblem) {
    Write-Host '  설치 완료!' -ForegroundColor Green
    Write-Host ('=' * 66) -ForegroundColor DarkGray
    Write-Info "작업 폴더: $Root"
    Write-Info "다음 단계: 사용법_윈도우.md 의 3단계에 따라 watch-tasks.ps1 을 켜면"
    Write-Info "          새 발주서(TASK.md)를 감시해 claude/task-... 브랜치로 작업 결과를 올립니다."
    Write-Info "          (main 브랜치에는 직접 올리지 않습니다. 한 실장이 검수 후 main에 반영합니다.)"
    exit 0
} else {
    Write-Host '  일부 단계가 완료되지 않았습니다. 위의 [X] / [!] 안내를 확인한 뒤 다시 실행하세요.' -ForegroundColor Yellow
    Write-Host ('=' * 66) -ForegroundColor DarkGray
    exit 1
}
