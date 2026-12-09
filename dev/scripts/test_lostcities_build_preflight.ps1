# Run on Windows PowerShell or PowerShell 7. Never uses the real mods/build tree.
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'build_lostcities_highway_compat.ps1'
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('id-lc-preflight-' + [guid]::NewGuid().ToString('N'))
$fixtureScripts = Join-Path $fixture 'dev/scripts'
$fixtureMods = Join-Path $fixture 'mods'
$fixtureBuild = Join-Path $fixture 'dev/packdev/lostcities-highway-compat/build'
$fixtureScript = Join-Path $fixtureScripts 'build_lostcities_highway_compat.ps1'
$sentinel = Join-Path $fixtureBuild 'must-survive.txt'
$missingLibraries = Join-Path $fixture 'missing-libraries'
$missingJdk = Join-Path $fixture 'missing-jdk'
$tests = 0

function Assert-Rejected {
    param([string]$Pattern, [string]$ExpectedHash = '')
    $argsMap = @{ MinecraftLibraries = $missingLibraries; JdkBin = $missingJdk }
    if ($ExpectedHash) { $argsMap.ExpectedLostCitiesSha1 = $ExpectedHash }
    $message = ''
    try {
        & $fixtureScript @argsMap | Out-Null
    } catch {
        $message = $_.Exception.Message
    }
    if ($message -notmatch $Pattern) {
        throw "Expected '$Pattern', received '$message'"
    }
    if (-not (Test-Path -LiteralPath $sentinel -PathType Leaf)) {
        throw 'Preflight removed existing build contents'
    }
    $script:tests++
}

try {
    New-Item -ItemType Directory -Path $fixtureScripts, $fixtureMods, $fixtureBuild -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $fixtureScript
    Set-Content -LiteralPath $sentinel -Value 'retain'
    Assert-Rejected 'found 0'
    $first = Join-Path $fixtureMods 'lostcities-fixture.jar'
    $second = Join-Path $fixtureMods 'lost-cities-other.jar'
    Set-Content -LiteralPath $first -Value 'synthetic fixture, not a game JAR'
    Assert-Rejected 'dependency mismatch'
    Set-Content -LiteralPath $second -Value 'duplicate synthetic fixture'
    Assert-Rejected 'found 2'
    Remove-Item -LiteralPath $second
    $fixtureHash = (Get-FileHash -LiteralPath $first -Algorithm SHA1).Hash
    # The override passes dependency identity checking, but must still stop at
    # the intentionally absent Minecraft libraries, before any build or cleanup.
    Assert-Rejected 'Missing build dependency' $fixtureHash
    Write-Output "Lost Cities build preflight: $tests fixture cases passed"
} finally {
    if (Test-Path -LiteralPath $fixture) {
        Remove-Item -LiteralPath $fixture -Recurse -Force
    }
}
