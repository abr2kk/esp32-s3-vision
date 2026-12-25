param([switch]$P6)
# Native USB acceptance. Close any Studio connection before starting.
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $python = ".venv\Scripts\python.exe"
    & $python -c "from link import Link,ports; p=ports(); assert len(p)==1,'Connect the native USB port'; l=Link(p[0]); print(l.connect(),l.machine); assert l.machine.startswith(('S3 Vision P1 ', 'S3 Vision P2 ', 'S3 Vision P6 ')); print(l.execute('import os; print(os.listdir())')); l.close()"
    if ($LASTEXITCODE) {throw "P1 USB identification failed"}
    & $python native/run_board.py usb native/check_board.py
    if ($LASTEXITCODE) {throw "Board check failed"}
    & $python test_device.py
    if ($LASTEXITCODE) {throw "USB capture failed"}
    if ($P6) {& $python test_studio.py --bench --p6} else {& $python test_studio.py --bench}
    if ($LASTEXITCODE) {throw "Studio test failed"}
    & $python -c "from link import Link,ports; l=Link(ports()[0]); print(l.connect()); print(l.execute('import os; print(os.listdir())')); l.s.write(bytes([2])); l.close()"
    if ($LASTEXITCODE) {throw "Reconnection failed"}
} finally {
    Pop-Location
}
