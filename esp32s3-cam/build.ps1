param([string]$Port, [string]$Cli)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (!$Cli) {
    $Cli = (Get-Command arduino-cli -ErrorAction SilentlyContinue).Source
    if (!$Cli) { $Cli = "D:\SoftWare\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe" }
}
$fqbn = "esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB"
& $Cli compile -b $fqbn --build-path "$PSScriptRoot\private\build" CameraWeb
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if ($Port) {
    & $Cli upload -b $fqbn --input-dir "$PSScriptRoot\private\build" -p $Port CameraWeb
    exit $LASTEXITCODE
}
