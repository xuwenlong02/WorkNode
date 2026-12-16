param([ValidateSet('debug', 'release')][string]$Mode = 'debug')
$ErrorActionPreference = 'Stop'

Push-Location -LiteralPath (Join-Path $PSScriptRoot '../mobile')
try {
    $version = [regex]::Match((Get-Content -LiteralPath pubspec.yaml -Raw), '(?m)^version:\s*(?<name>[\d.]+)\+(?<code>\d+)\s*$')
    if (-not $version.Success) { throw 'pubspec.yaml must contain a version and build number.' }
    & flutter build apk "--$Mode"
    if ($LASTEXITCODE -ne 0) { throw 'Flutter APK build failed.' }

    $builtApk = "build/app/outputs/flutter-apk/app-$Mode.apk"
    $sdkSetting = Get-Content -LiteralPath android/local.properties | Where-Object { $_.StartsWith('sdk.dir=') } | Select-Object -First 1
    $sdkDirectory = $sdkSetting.Substring(8).Replace('\\', '\').Replace('\:', ':')
    $aapt = Get-ChildItem -LiteralPath (Join-Path $sdkDirectory 'build-tools') -Filter aapt.exe -Recurse |
        Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $aapt) { throw 'Android aapt was not found; cannot verify the APK version.' }
    $badging = & $aapt.FullName dump badging $builtApk
    if ($LASTEXITCODE -ne 0) { throw 'Could not read the built APK manifest.' }
    $manifest = [regex]::Match(($badging -join "`n"), "package: name='(?<package>[^']+)' versionCode='(?<code>\d+)' versionName='(?<name>[^']+)'")
    if (-not $manifest.Success -or $manifest.Groups['package'].Value -ne 'org.worknode.worknode_companion' -or
        $manifest.Groups['name'].Value -ne $version.Groups['name'].Value -or $manifest.Groups['code'].Value -ne $version.Groups['code'].Value) {
        throw 'Built APK package/version does not match the current project.'
    }

    $artifact = "build/app/outputs/flutter-apk/WorkNode-Companion-$($version.Groups['name'].Value)-build$($version.Groups['code'].Value)-$Mode.apk"
    Copy-Item -LiteralPath $builtApk -Destination $artifact
    $hash = (Get-FileHash -LiteralPath $artifact -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content -LiteralPath "$artifact.sha256" -Encoding ascii -Value "$hash  $([IO.Path]::GetFileName($artifact))"
    Write-Output "Verified APK: $((Resolve-Path -LiteralPath $artifact).Path)"
    Write-Output "SHA256: $hash"
} finally {
    Pop-Location
}
