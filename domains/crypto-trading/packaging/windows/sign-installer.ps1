param(
    [Parameter(Mandatory=$true)][string]$InstallerPath,
    [Parameter(Mandatory=$true)][string]$CertificatePath,
    [Parameter(Mandatory=$true)][string]$TimestampServer
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path -LiteralPath $InstallerPath)) { throw "Installer not found." }
if (-not (Test-Path -LiteralPath $CertificatePath)) { throw "Signing certificate not found." }
$Password = Read-Host "PFX password" -AsSecureString
$Cert = Import-PfxCertificate -FilePath $CertificatePath -CertStoreLocation "Cert:\CurrentUser\My" -Password $Password |
    Where-Object { $_.HasPrivateKey } | Select-Object -First 1
if (-not $Cert) { throw "Certificate has no private key." }
$Signtool = (Get-Command signtool.exe -ErrorAction Stop).Source
& $Signtool sign /sha1 $Cert.Thumbprint /s My /fd SHA256 /td SHA256 /tr $TimestampServer $InstallerPath
if ($LASTEXITCODE -ne 0) { throw "Authenticode signing failed." }
& $Signtool verify /pa /v $InstallerPath
if ($LASTEXITCODE -ne 0) { throw "Signature verification failed." }
Get-FileHash -Algorithm SHA256 -LiteralPath $InstallerPath
