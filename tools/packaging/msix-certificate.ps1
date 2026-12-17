param([Parameter(Mandatory=$true)][string]$Destination, [string]$Thumbprint, [string]$StorePublisher)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$now = Get-Date
$valid = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Where-Object {
    $_.HasPrivateKey -and $_.NotBefore -le $now -and $_.NotAfter -gt $now
}
if ($Thumbprint) {
    $certificate = $valid | Where-Object Thumbprint -eq $Thumbprint | Select-Object -First 1
    if (-not $certificate) { throw 'No valid signing certificate with this thumbprint in CurrentUser\My.' }
} else {
    $subject = if ($StorePublisher) { $StorePublisher } else { 'CN=WorkNode Local Test' }
    $label = if ($StorePublisher) { 'WorkNode MSIX Store Submission' } else { 'WorkNode MSIX Local Test' }
    $certificate = $valid | Where-Object {
        $_.Subject -eq $subject -and $_.Issuer -eq $subject -and $_.FriendlyName -eq $label
    } | Sort-Object NotAfter -Descending | Select-Object -First 1
    if (-not $certificate) {
        $certificate = New-SelfSignedCertificate -Type Custom -Subject $subject -FriendlyName $label `
            -KeyUsage DigitalSignature -KeyExportPolicy NonExportable -KeyAlgorithm RSA -KeyLength 3072 `
            -HashAlgorithm SHA256 -CertStoreLocation Cert:\CurrentUser\My -NotAfter $now.AddYears(2) `
            -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')
    }
}
Export-Certificate -Cert $certificate -FilePath $Destination -Type CERT | Out-Null
$certificate | Select-Object Subject,Thumbprint | ConvertTo-Json -Compress
