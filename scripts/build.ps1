$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$JavaCmd = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME "bin\java.exe" } else { "java" }
try {
    $VersionOutput = & $JavaCmd -version 2>&1
} catch {
    throw "JDK 25 is required, but java was not found. Install JDK 25 and set JAVA_HOME."
}

if (($VersionOutput -join "`n") -notmatch 'version "([^"]+)"') {
    throw "Could not determine Java version. Install JDK 25 and set JAVA_HOME."
}

$JavaVersion = $Matches[1]
$Major = if ($JavaVersion.StartsWith("1.")) {
    [int]($JavaVersion.Split(".")[1])
} else {
    [int]($JavaVersion.Split(".")[0])
}

if ($Major -lt 25) {
    throw "JDK 25 is required for Minecraft 26.2. Current java version: $JavaVersion. Set JAVA_HOME to a JDK 25 installation."
}

if (-not (Test-Path ".\gradlew.bat")) {
    throw "Gradle wrapper is missing. Expected .\gradlew.bat pinned to Gradle 9.5.0."
}

.\gradlew.bat build

Write-Host "Built mod jars:"
Get-ChildItem build\libs -Filter *.jar | ForEach-Object { $_.FullName }
