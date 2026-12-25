param([int]$Jobs=12)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
$pkg = "$HOME\.platformio\packages"
$env:IDF_PATH = "$pkg\framework-espidf"
$env:IDF_COMPONENT_MANAGER = '0'
$env:IDF_MAINTAINER = '1'
$env:ESP_ROM_ELF_DIR = "$pkg\tool-esp-rom-elfs"
$env:IDF_PYTHON_ENV_PATH = (Resolve-Path ..\esp32s3-cam\private\builder).Path
$env:PATH = "$env:IDF_PYTHON_ENV_PATH\Scripts;$pkg\tool-cmake\bin;$pkg\tool-ninja;$pkg\toolchain-xtensa-esp-elf\bin;$pkg\toolchain-esp32ulp\bin;$env:PATH"
$py = "$env:IDF_PYTHON_ENV_PATH\Scripts\python.exe"
cmake -G Ninja -S . -B private\b -DIDF_TARGET=esp32s3 -DPYTHON_DEPS_CHECKED=1 "-DPYTHON=$py"
if($LASTEXITCODE){exit $LASTEXITCODE}
cmake --build private\b --parallel $Jobs
exit $LASTEXITCODE
} finally {
    Pop-Location
}
