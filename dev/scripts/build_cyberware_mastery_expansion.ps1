$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'packdev\cyberware-mastery-expansion'
$source = Join-Path $project 'src\main\java'
$resources = Join-Path $project 'src\main\resources'
$build = Join-Path $project 'build'
$classes = Join-Path $build 'classes'
$staging = Join-Path $build 'staging'
$dependencies = Join-Path $build 'dependencies'
$mods = Join-Path (Split-Path -Parent $root) 'mods'
$output = Join-Path $mods 'infinite-domain-cyberware-mastery-1.0.0.jar'
$candidate = Join-Path $build 'infinite-domain-cyberware-mastery-1.0.0.jar'

& (Join-Path $root 'scripts\generate_cyberware_mastery_resources.ps1')

$minecraftRoot = 'C:\Users\Admin\curseforge\minecraft\Install\libraries'
$dependencyPaths = @(
    (Join-Path $minecraftRoot 'net\minecraft\client\1.21.1-20240808.144430\client-1.21.1-20240808.144430-srg.jar'),
    (Join-Path $minecraftRoot 'net\neoforged\fancymodloader\loader\4.0.43\loader-4.0.43.jar'),
    (Join-Path $minecraftRoot 'net\neoforged\bus\8.0.5\bus-8.0.5.jar'),
    (Join-Path $minecraftRoot 'net\neoforged\mergetool\2.0.7\mergetool-2.0.7-api.jar'),
    (Join-Path $minecraftRoot 'com\mojang\brigadier\1.3.10\brigadier-1.3.10.jar'),
    (Join-Path $minecraftRoot 'net\neoforged\neoforge\21.1.248\neoforge-21.1.248-universal.jar'),
    (Join-Path $mods 'createcybernetics-0.5.1-neoforge-1.21.1-HOTFIX.jar')
)
$javac = 'C:\Program Files\Pylo\MCreator\jdk\bin\javac.exe'
$jar = 'C:\Program Files\Pylo\MCreator\jdk\bin\jar.exe'
foreach ($required in @($dependencyPaths + $javac + $jar)) { if (-not (Test-Path -LiteralPath $required)) { throw "Missing build dependency: $required" } }

foreach ($directory in @($classes, $staging, $dependencies)) {
    if (Test-Path -LiteralPath $directory) {
        $buildRoot = (Resolve-Path -LiteralPath $build).Path.TrimEnd('\') + '\'
        $target = (Resolve-Path -LiteralPath $directory).Path
        if (!$target.StartsWith($buildRoot, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Build directory is outside the project: $target"
        }
        Remove-Item -LiteralPath $target -Recurse -Force
    }
}
New-Item -ItemType Directory -Path $classes, $staging, $dependencies -Force | Out-Null
$classpath = @()
foreach ($dependency in $dependencyPaths) {
    $copy = Join-Path $dependencies ([IO.Path]::GetFileName($dependency))
    Copy-Item -LiteralPath $dependency -Destination $copy -Force
    $classpath += $copy
}
$sources = Get-ChildItem -LiteralPath $source -Recurse -Filter '*.java' | Select-Object -ExpandProperty FullName
& $javac --release 21 -proc:none -classpath ($classpath -join ';') -d $classes $sources
if ($LASTEXITCODE -ne 0) { throw "javac failed with exit code $LASTEXITCODE" }
Copy-Item -Path (Join-Path $classes '*') -Destination $staging -Recurse -Force
Copy-Item -Path (Join-Path $resources '*') -Destination $staging -Recurse -Force
Push-Location $staging
try {
    & $jar "-J-Djava.io.tmpdir=$build" --create --file $candidate .
    if ($LASTEXITCODE -ne 0) { throw "jar failed with exit code $LASTEXITCODE" }
} finally { Pop-Location }
[IO.File]::Move($candidate, $output, $true)
foreach ($old in Get-ChildItem -LiteralPath $mods -Filter 'infinite-domain-cyberware-mastery-*.jar') {
    if ($old.FullName -ne $output) { Remove-Item -LiteralPath $old.FullName -Force }
}
Write-Output "Built $output"
