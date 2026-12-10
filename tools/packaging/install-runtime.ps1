[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$InstallDirectory,
    [ValidateSet('runtime','knowledge')][string]$Profile = 'runtime',
    [string]$IndexUrl = '',
    [string]$PythonMirror = ''
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$root = [IO.Path]::GetFullPath($InstallDirectory)
$installer = Join-Path $root 'installer'
$manifest = Get-Content -LiteralPath (Join-Path $installer 'release.json') -Raw -Encoding UTF8 | ConvertFrom-Json
# The same script installs WorkNode and the independent mirror: say which one in the log.
$product = if ($manifest.product) { [string]$manifest.product } else { 'WorkNode' }
$logDirectory = Join-Path $root 'install-logs'
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$log = Join-Path $logDirectory ('install-' + $Profile + '.log')

function Invoke-Checked([string]$Executable, [string[]]$Arguments) {
    $previousPreference = $ErrorActionPreference
    try {
        # PowerShell 5.1 wraps native stderr as ErrorRecord, including ordinary
        # uv progress messages. The native exit code determines success.
        $ErrorActionPreference = 'Continue'
        & $Executable @Arguments 2>&1 | ForEach-Object {
            $line = $_.ToString()
            Write-Host $line
            Add-Content -LiteralPath $log -Value $line -Encoding UTF8
        }
        $exitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousPreference }
    if ($exitCode -ne 0) { throw ('Command failed ({0}): {1}' -f $exitCode, $Executable) }
}

try {
    if (-not [Environment]::Is64BitOperatingSystem) { throw ($product + ' requires 64-bit Windows 10 or later.') }
    if ([string]::IsNullOrWhiteSpace($IndexUrl)) { $IndexUrl = $manifest.index_url }
    if (-not $IndexUrl.StartsWith('https://')) { throw 'The package index must use HTTPS.' }
    Write-Host ('Preparing ' + $product + ' ' + $manifest.version + ' / ' + $Profile)
    $env:UV_NO_CONFIG = '1'
    $env:UV_DEFAULT_INDEX = $IndexUrl
    $env:UV_SYSTEM_CERTS = 'true'
    $env:UV_PYTHON_NO_REGISTRY = '1'
    $env:UV_PYTHON_INSTALL_REGISTRY = 'false'
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $root 'python'
    $env:UV_CACHE_DIR = Join-Path $env:LOCALAPPDATA 'WorkNode\cache\uv'
    Remove-Item Env:UV_PYTHON_PREFERENCE -ErrorAction SilentlyContinue
    Remove-Item Env:UV_NO_MANAGED_PYTHON -ErrorAction SilentlyContinue
    $env:PYTHONUTF8 = '1'
    $env:WORKNODE_DATA_DIR = Join-Path $env:LOCALAPPDATA 'WorkNode'
    $env:QT_API = 'pyqt6'
    if ($PythonMirror) { $env:UV_PYTHON_INSTALL_MIRROR = $PythonMirror }
    $downloads = Join-Path $root 'runtime-downloads'
    $tools = Join-Path $root 'runtime-tools'
    New-Item -ItemType Directory -Path $downloads,$tools -Force | Out-Null
    $archive = Join-Path $downloads ('uv-' + $manifest.uv.version + '.zip')
    if (-not (Test-Path -LiteralPath $archive) -or
        (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest.uv.sha256) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $partial = $archive + '.download'
        for ($attempt=1; $attempt -le 3; $attempt++) {
            try { Invoke-WebRequest -UseBasicParsing -Uri $manifest.uv.url -OutFile $partial -TimeoutSec 180; break }
            catch { if ($attempt -eq 3) { throw }; Start-Sleep -Seconds 2 }
        }
        if ((Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifest.uv.sha256) {
            throw 'uv download checksum mismatch. Please retry the installer.'
        }
        Move-Item -LiteralPath $partial -Destination $archive -Force
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($archive)
    try {
        $entries = @($zip.Entries | Where-Object { $_.Name -eq 'uv.exe' })
        if ($entries.Count -ne 1) { throw 'Invalid uv archive.' }
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[0], (Join-Path $tools 'uv.exe'), $true)
    } finally { $zip.Dispose() }
    $uv = Join-Path $tools 'uv.exe'
    $environment = Join-Path $root 'runtime'
    $python = Join-Path $environment 'Scripts\python.exe'
    $ready = Join-Path $environment 'runtime.ready'
    if ($Profile -eq 'runtime') {
        if (Test-Path -LiteralPath $ready) { Remove-Item -LiteralPath $ready }
        if (-not (Test-Path -LiteralPath $python)) {
            Write-Host ('Downloading private Python ' + $manifest.python + '...')
            $pythonRequest = 'cpython-' + $manifest.python + '-windows-x86_64-none'
            Invoke-Checked $uv @('venv','--managed-python','--python',$pythonRequest,'--seed',$environment)
        }
    } elseif (-not (Test-Path -LiteralPath $python)) { throw 'Install the main runtime first.' }
    $lock = Join-Path $installer ($Profile + '.lock')
    $expected = $manifest.locks.$Profile
    if ((Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
        throw 'Dependency lock checksum mismatch. Please rebuild the installer.'
    }
    Write-Host ('Downloading and installing ' + $Profile + ' dependencies...')
    Invoke-Checked $uv @('pip','install','--python',$python,'--index-url',$IndexUrl,
        '--require-hashes','--only-binary',':all:','-r',$lock)
    Invoke-Checked $uv @('pip','check','--python',$python)
    if ($Profile -eq 'runtime') {
        Invoke-Checked $python @('-X','utf8',(Join-Path $installer 'check_runtime.py'))
        [IO.File]::WriteAllText($ready, $manifest.release_id, [Text.UTF8Encoding]::new($false))
    } else {
        Invoke-Checked $python @('-X','utf8','-c','import chromadb, sentence_transformers')
    }
    Write-Host ($product + ' dependencies are ready.')
    exit 0
} catch {
    $message = $_.Exception.Message
    Add-Content -LiteralPath $log -Value $message -Encoding UTF8
    Write-Host ('Installation failed: ' + $message)
    Write-Host ('Log: ' + $log)
    exit 1
}
