$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$itemReference = Join-Path $root 'dev\docs\art-direction\darknet-broker-items-reference.png'
$itemOutput = Join-Path $root 'kubejs\assets\kubejs\textures\item'
if (-not (Test-Path -LiteralPath $itemReference)) {
    throw "Missing Darknet Broker item art: $itemReference"
}

New-Item -ItemType Directory -Path $itemOutput -Force | Out-Null
Add-Type -AssemblyName System.Drawing

$reference = [System.Drawing.Bitmap]::new($itemReference)
try {
    $icons = @(
        @{ Name = 'darknet_scrip'; X = 45; Y = 38; Size = 650 },
        @{ Name = 'ghost_market_cipher'; X = 753; Y = 38; Size = 650 },
        @{ Name = 'black_ledger_writ'; X = 1490; Y = 38; Size = 650 }
    )

    foreach ($icon in $icons) {
        $target = [System.Drawing.Bitmap]::new(32, 32, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        try {
            $graphics = [System.Drawing.Graphics]::FromImage($target)
            try {
                $graphics.Clear([System.Drawing.Color]::Transparent)
                $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
                $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
                $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::Half
                $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::None
                $destination = [System.Drawing.Rectangle]::new(0, 0, 32, 32)
                $crop = [System.Drawing.Rectangle]::new($icon.X, $icon.Y, $icon.Size, $icon.Size)
                $graphics.DrawImage($reference, $destination, $crop, [System.Drawing.GraphicsUnit]::Pixel)
            } finally {
                $graphics.Dispose()
            }

            $path = Join-Path $itemOutput ($icon.Name + '.png')
            $target.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
            Write-Output "Generated $path"
        } finally {
            $target.Dispose()
        }
    }
} finally {
    $reference.Dispose()
}
