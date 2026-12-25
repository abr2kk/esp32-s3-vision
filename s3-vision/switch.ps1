param([ValidateSet('Install','MicroPython','Preview','YOLO','Flow','RestoreLayout')][string]$Mode='MicroPython',[string]$Port='')
throw 'Historical partition layout only. Disabled to protect S3 Vision P6 and its filesystem.'
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
  $tool="$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe"
  $py=if(Test-Path .venv\Scripts\python.exe){'.venv\Scripts\python.exe'}else{'python'}
  $uart= & $py -c "from serial.tools.list_ports import comports;print(next((p.device for p in comports() if p.serial_number=='CONFIGURE_UART_SERIAL' and p.vid==0x1a86 and p.pid==0x55d3),''))"
  if (!$Port){$Port=$uart}
  if (!$Port -or $Port -ne $uart){throw 'Connect the CH343 UART port on the configured board.'}
  & $py layout.py
  if ($LASTEXITCODE){throw 'Invalid backup or firmware'}
  $opts=@('--chip','esp32s3','--port',$Port,'--baud','1500000')
  $mac=& $tool @opts read-mac
  if ($LASTEXITCODE -or !($mac -match 'MAC:\s+CONFIGURE_BOARD_MAC')){throw 'Unexpected board or UART busy'}
  function Invoke-FlashTool {
    & $tool @opts @args
    if ($LASTEXITCODE){throw 'Failed flash operation'}
  }
  if ($Mode -eq 'Install') {
    Invoke-FlashTool verify-flash 0x8000 private/old-table.bin 0x610000 private/old-select.bin
    Invoke-FlashTool verify-flash 0xc20000 private/empty-tail.bin
    Invoke-FlashTool write-flash 0xc20000 private/mpy.bin
    Invoke-FlashTool write-flash 0x8000 private/table.bin 0x610000 private/MicroPython.bin
  } else {
    Invoke-FlashTool verify-flash 0x8000 private/table.bin
    if ($Mode -eq 'RestoreLayout') {
      Invoke-FlashTool write-flash 0x8000 private/old-table.bin 0x610000 private/old-select.bin
    } else {
      Invoke-FlashTool write-flash 0x610000 "private/$Mode.bin"
    }
  }
} finally { Pop-Location }
