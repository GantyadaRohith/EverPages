# Back up the EverPages database with mongodump on Windows.
# Usage: $env:MONGODB_URI="mongodb+srv://..."; .\scripts\backup_mongo.ps1 [output-dir]
param([string]$OutDir = "backups")

if (-not $env:MONGODB_URI) {
    Write-Error "MONGODB_URI is not set."
    exit 1
}
$db = if ($env:MONGODB_DB_NAME) { $env:MONGODB_DB_NAME } else { "everpages" }
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$archive = Join-Path $OutDir "$db-$stamp.archive.gz"

mongodump --uri $env:MONGODB_URI --db $db --archive=$archive --gzip
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Backup written to $archive"
