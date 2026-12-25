param([int]$Jobs = 12)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$root = $PSScriptRoot.Replace('\','/')
$pkg = "$HOME\.platformio\packages"
$env:IDF_PATH = "$root/work/idf"
$env:IDF_VERSION = "5.5.4"
$env:IDF_COMPONENT_MANAGER = "0"
$env:ESP_ROM_ELF_DIR = "$pkg\tool-esp-rom-elfs"
$env:IDF_PYTHON_ENV_PATH = "$root/work/venv"
$env:MICROPY_MPYCROSS = "$env:IDF_PYTHON_ENV_PATH/Lib/site-packages/mpy_cross/mpy-cross.exe"
$env:PATH = "$env:IDF_PYTHON_ENV_PATH/Scripts;$pkg\tool-cmake\bin;$pkg\tool-ninja;$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esp-x32\2601\bin;$pkg\toolchain-esp32ulp\bin;$env:PATH"
$py = "$env:IDF_PYTHON_ENV_PATH/Scripts/python.exe"
$port = "$root/work/micropython-1.29.0/ports/esp32"
& $py prepare.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py lab_table.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$opts = @(
    '-DEXCLUDE_COMPONENTS=cmock',
    '-DIDF_TARGET=esp32s3', '-DPYTHON_DEPS_CHECKED=1', "-DPYTHON=$py",
    "-DPython3_EXECUTABLE=$py", "-DEXTRA_COMPONENT_DIRS=$root/work/components",
    '-DMICROPY_BOARD=S3_VISION', "-DMICROPY_BOARD_DIR=$root/board",
    "-DUSER_C_MODULES=$root/micropython.cmake",
    '-DMICROPY_CAMERA_MODEL=FREENOVE_ESP32S3_CAM', '-DMP_CAMERA_DRIVER_VERSION=v2.2.0'
)
cmake -G Ninja -S $port -B work/b @opts
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# Regenerate frozen qstr references when the user module adds names.
if (Test-Path -LiteralPath work/b/frozen_content.c) {
    Remove-Item -LiteralPath work/b/frozen_content.c
}
cmake --build work/b --parallel $Jobs
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py pack.py
exit $LASTEXITCODE
