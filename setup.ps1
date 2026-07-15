# setup.ps1 - Windows installation helper
# Adds the current directory to the User PATH environment variable.

$currentDir = Get-Location
$pathType = [System.EnvironmentVariableTarget]::User
$currentPath = [System.Environment]::GetEnvironmentVariable("Path", $pathType)

if ($currentPath -split ';' -contains $currentDir) {
    Write-Host "✓ Directory is already in your PATH." -ForegroundColor Green
} else {
    $newPath = $currentPath + ";" + $currentDir
    # Remove any duplicate semicolons
    $newPath = $newPath -replace ';+', ';'
    [System.Environment]::SetEnvironmentVariable("Path", $newPath, $pathType)
    Write-Host "✓ Successfully added $currentDir to your user PATH!" -ForegroundColor Green
    Write-Host "Please restart your terminal/PowerShell for the changes to take effect." -ForegroundColor Yellow
}
