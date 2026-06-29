param(
    [string]$OutputDirectory = "dist"
)

$ErrorActionPreference = "Stop"

if (Test-Path "assets\mic.ico") {
    $iconArgs = @("--icon", "assets\mic.ico")
} else {
    $iconArgs = @()
}

pyinstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name AirType `
    --add-data "assets;assets" `
    --add-data "config;config" `
    @iconArgs `
    main.py

Write-Host "Build completed. Output is in $OutputDirectory."