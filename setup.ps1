# setup.ps1 - Windows PowerShell installation helper for mkjournal
# Adds the script directory to the User PATH environment variable.

$targetDir = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).ProviderPath }
$pathType = [System.EnvironmentVariableTarget]::User
$currentPath = [System.Environment]::GetEnvironmentVariable("Path", $pathType)

if (-not $currentPath) {
    $currentPath = ""
}

$pathList = $currentPath -split ';' | Where-Object { $_ -ne "" }

if ($pathList -contains $targetDir) {
    Write-Host "✓ Directory ($targetDir) is already in your user PATH." -ForegroundColor Green
} else {
    $newPathList = $pathList + $targetDir
    $newPath = $newPathList -join ';'
    [System.Environment]::SetEnvironmentVariable("Path", $newPath, $pathType)
    Write-Host "✓ Successfully added $targetDir to your user PATH!" -ForegroundColor Green
    Write-Host "Please restart your PowerShell or Command Prompt for the changes to take effect." -ForegroundColor Yellow
}
