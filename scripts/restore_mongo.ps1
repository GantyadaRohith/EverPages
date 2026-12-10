# Restore an EverPages mongodump archive on Windows.
# Usage: $env:MONGODB_URI="..."; .\scripts\restore_mongo.ps1 .\backups\file.archive.gz
param([Parameter(Mandatory = $true)][string]$Archive)

if (-not $env:MONGODB_URI) {
    Write-Error "MONGODB_URI is not set."
    exit 1
}
if (-not (Test-Path $Archive)) {
    Write-Error "Archive not found: $Archive"
    exit 1
}
$db = if ($env:MONGODB_DB_NAME) { $env:MONGODB_DB_NAME } else { "everpages" }
Write-Host "This restores into database '$db' and can overwrite documents."
$confirm = Read-Host "Type the database name to continue"
if ($confirm -ne $db) {
    Write-Host "Restore cancelled."
    exit 1
}

mongorestore --uri $env:MONGODB_URI --nsInclude="$db.*" --archive=$Archive --gzip
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Restore finished from $Archive"
