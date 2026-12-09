param(
    # CurseForge profile pins Lost Cities 8.4.1, file ID 8602197.
    # An explicit override is for a separately reviewed dependency, not auto-upgrades.
    [ValidatePattern('^[0-9a-fA-F]{40}$')]
    [string]$ExpectedLostCitiesSha1 = '20d2b334e5a7c0c41ead82cef16cc64f779f334d',
    [string]$MinecraftLibraries = 'C:\Users\Admin\curseforge\minecraft\Install\libraries',
    [string]$JdkBin = 'C:\Program Files\Pylo\MCreator\jdk\bin'
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$project = Join-Path $root 'dev\packdev\lostcities-highway-compat'
$source = Join-Path $project 'src\main\java'
$resources = Join-Path $project 'src\main\resources'
$build = Join-Path $project 'build'
$classes = Join-Path $build 'classes'
$staging = Join-Path $build 'staging'
$dependencies = Join-Path $build 'dependencies'
$mods = Join-Path $root 'mods'
$output = Join-Path $mods 'infinite-domain-lostcities-highway-compat-1.0.0.jar'

$minecraftRoot = $MinecraftLibraries
$minecraft = Join-Path $minecraftRoot 'net\minecraft\client\1.21.1-20240808.144430\client-1.21.1-20240808.144430-srg.jar'
$loader = Join-Path $minecraftRoot 'net\neoforged\fancymodloader\loader\4.0.43\loader-4.0.43.jar'
$eventBus = Join-Path $minecraftRoot 'net\neoforged\bus\8.0.5\bus-8.0.5.jar'
$brigadier = Join-Path $minecraftRoot 'com\mojang\brigadier\1.3.10\brigadier-1.3.10.jar'
$dataFixer = Join-Path $minecraftRoot 'com\mojang\datafixerupper\8.0.16\datafixerupper-8.0.16.jar'
$distMarker = Join-Path $minecraftRoot 'net\neoforged\mergetool\2.0.7\mergetool-2.0.7-api.jar'
$neoForge = Join-Path $minecraftRoot 'net\neoforged\neoforge\21.1.248\neoforge-21.1.248-universal.jar'
$mixin = Join-Path $minecraftRoot 'net\fabricmc\sponge-mixin\0.15.2+mixin.0.8.7\sponge-mixin-0.15.2+mixin.0.8.7.jar'
$mixinExtrasEntry = 'META-INF/jarjar/mixinextras-neoforge-0.5.3.jar'
# Match the audit tool's naming policy; never choose one of several JARs silently.
$lostCitiesCandidates = @(Get-ChildItem -LiteralPath $mods -File -Filter '*.jar' |
    Where-Object { $_.Name -match '^lost[ _-]?cities(?:[-_.]|\d)' })
if ($lostCitiesCandidates.Count -ne 1) {
    throw "Expected exactly one Lost Cities JAR in $mods; found $($lostCitiesCandidates.Count). Candidates: $($lostCitiesCandidates.Name -join ', ')"
}
$lostCities = $lostCitiesCandidates[0].FullName
$lostCitiesHash = (Get-FileHash -LiteralPath $lostCities -Algorithm SHA1).Hash
if ($lostCitiesHash -ne $ExpectedLostCitiesSha1) {
    throw "Lost Cities dependency mismatch: $lostCities (SHA1 $lostCitiesHash). Expected $ExpectedLostCitiesSha1. Review installed hook signatures before explicitly selecting another reviewed hash."
}
$lostCitiesSha256 = (Get-FileHash -LiteralPath $lostCities -Algorithm SHA256).Hash
Write-Output "Lost Cities dependency: $lostCities (SHA256 $lostCitiesSha256)"
$javac = Join-Path $JdkBin 'javac.exe'
$jar = Join-Path $JdkBin 'jar.exe'

foreach ($required in @($minecraft, $loader, $eventBus, $brigadier, $dataFixer, $distMarker, $neoForge, $mixin, $lostCities, $javac, $jar)) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "Missing build dependency: $required"
    }
}

if (Test-Path -LiteralPath $build) {
    $resolvedBuild = (Resolve-Path -LiteralPath $build).ProviderPath
    $expectedBuild = [IO.Path]::GetFullPath((Join-Path $root 'dev\packdev\lostcities-highway-compat\build'))
    if ($resolvedBuild -ne $expectedBuild -or (Get-Item -LiteralPath $resolvedBuild).Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw "Unexpected build directory: $resolvedBuild"
    }
    Remove-Item -LiteralPath $resolvedBuild -Recurse -Force
}
New-Item -ItemType Directory -Path $classes, $staging, $dependencies -Force | Out-Null

$localClasspath = @()
foreach ($dependency in @($minecraft, $loader, $eventBus, $brigadier, $dataFixer, $distMarker, $neoForge, $mixin, $lostCities)) {
    $localCopy = Join-Path $dependencies ([System.IO.Path]::GetFileName($dependency))
    Copy-Item -LiteralPath $dependency -Destination $localCopy -Force
    if ($dependency -eq $lostCities) {
        $copySha1 = (Get-FileHash -LiteralPath $localCopy -Algorithm SHA1).Hash
        $copySha256 = (Get-FileHash -LiteralPath $localCopy -Algorithm SHA256).Hash
        if ($copySha1 -ne $ExpectedLostCitiesSha1 -or $copySha256 -ne $lostCitiesSha256) {
            throw "Lost Cities dependency changed during build staging: $localCopy"
        }
    }
    $localClasspath += $localCopy
}
$neoForgeArchive = [IO.Compression.ZipFile]::OpenRead($neoForge)
try {
    $mixinExtras = $neoForgeArchive.GetEntry($mixinExtrasEntry)
    if ($null -eq $mixinExtras) { throw "Missing $mixinExtrasEntry in $neoForge" }
    $localMixinExtras = Join-Path $dependencies $mixinExtras.Name
    [IO.Compression.ZipFileExtensions]::ExtractToFile($mixinExtras, $localMixinExtras)
    $localClasspath += $localMixinExtras
} finally {
    $neoForgeArchive.Dispose()
}

$sources = Get-ChildItem -LiteralPath $source -Recurse -Filter '*.java' | Select-Object -ExpandProperty FullName
$classpath = $localClasspath -join ';'
& $javac --release 21 -proc:none -classpath $classpath -d $classes $sources
if ($LASTEXITCODE -ne 0) { throw "javac failed with exit code $LASTEXITCODE" }

Copy-Item -Path (Join-Path $classes '*') -Destination $staging -Recurse -Force
Copy-Item -Path (Join-Path $resources '*') -Destination $staging -Recurse -Force

$builtJar = Join-Path $build ([IO.Path]::GetFileName($output))
& $jar "-J-Djava.io.tmpdir=$build" --create --file $builtJar -C $staging .
if ($LASTEXITCODE -ne 0) { throw "jar failed with exit code $LASTEXITCODE" }
Move-Item -LiteralPath $builtJar -Destination $output -Force

Write-Output "Built $output"
