$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Properties = @{}
Get-Content gradle.properties | ForEach-Object {
    if ($_ -match '^([^#=]+)=(.*)$') { $Properties[$Matches[1]] = $Matches[2] }
}
$RequiredJava = [int]$Properties["java_version"]
$MinecraftVersion = $Properties["minecraft_version"]
if (-not $RequiredJava -or -not $MinecraftVersion) {
    throw "java_version and minecraft_version must be set in gradle.properties."
}

$JavaCmd = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME "bin\java.exe" } else { "java" }
try {
    $VersionOutput = & $JavaCmd -version 2>&1
} catch {
    throw "JDK $RequiredJava is required, but java was not found. Install it and set JAVA_HOME."
}

if (($VersionOutput -join "`n") -notmatch 'version "([^"]+)"') {
    throw "Could not determine Java version. Install JDK $RequiredJava and set JAVA_HOME."
}

$JavaVersion = $Matches[1]
$Major = if ($JavaVersion.StartsWith("1.")) {
    [int]($JavaVersion.Split(".")[1])
} else {
    [int]($JavaVersion.Split(".")[0])
}

if ($Major -lt $RequiredJava) {
    throw "JDK $RequiredJava is required for Minecraft $MinecraftVersion. Current java version: $JavaVersion. Set JAVA_HOME to a JDK $RequiredJava installation."
}

if (-not (Test-Path ".\gradlew.bat")) {
    throw "Gradle wrapper is missing. Expected .\gradlew.bat pinned to Gradle 9.5.0."
}

.\gradlew.bat build

Write-Host "Built mod jars:"
Get-ChildItem build\libs -Filter *.jar | ForEach-Object { $_.FullName }
