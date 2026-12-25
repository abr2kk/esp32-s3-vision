# P6 固件和 Studio P6.4

在文件页面选择 Download raw file 下载。Windows ZIP 包含示例，可单独下载示例 ZIP。解压后双击 Start.cmd，使用方法见[首页](../README.md)。

| 文件 | 用途 |
| --- | --- |
| [Windows x64 上位机](S3VisionP6_4-Windows.zip) | 已打包 Studio、运行库、模板和示例 |
| [示例与 API](S3VisionP6_4-Examples.zip) | 96 个示例、模板、索引和接口说明 |
| [16 MiB 出厂镜像](s3-vision-p6-16MiB.bin) | 地址 0x000000，含引导程序、分区表和应用，数据区为空 |
| [仅应用镜像](s3-vision-p6-app.bin) | 地址 0x010000，仅用于分区完全相同的 P6 单应用布局 |
| [分区表](s3-vision-p6-partitions.bin) | 与设备 0x008000 处的 3072 字节做比对 |
| [SHA256SUMS](SHA256SUMS) | 上述五个文件的 SHA-256 |

## 选择镜像

**整片写入会清除已有应用、设置和用户文件。** 先备份需要的数据。仅适用于已确认引脚匹配的 ESP32-S3 N16R8 + OV3660，且未启用安全启动或 Flash 加密。核实硬件与文件摘要后再操作。使用 CH343 数据口，关闭串口工具。下方采用 esptool 5 命令格式，将 COM12 换成实际串口。仅选择一种写入方式。

先在下载目录核对文件与板子。

```powershell
Get-FileHash -Algorithm SHA256 *.bin,*.zip
Get-Content SHA256SUMS
esptool --chip esp32s3 --port COM12 flash-id
esptool --chip esp32s3 --port COM12 get-security-info
```

首次安装完整系统，或经确认从其他布局迁移时使用整片镜像。

```powershell
esptool --chip esp32s3 --port COM12 --baud 921600 write-flash 0x0 s3-vision-p6-16MiB.bin
```

只更新应用前，先验证设备分区表。验证失败时停止。以下命令不写 VFS。

```powershell
esptool --chip esp32s3 --port COM12 verify-flash 0x8000 s3-vision-p6-partitions.bin
if ($LASTEXITCODE -ne 0) { throw 'Partition table mismatch' }
esptool --chip esp32s3 --port COM12 --baud 921600 write-flash 0x10000 s3-vision-p6-app.bin
```

完成后复位并换到原生 USB / OTG 口。更多信息见[固件说明](../s3-vision/native/README.md)和[第三方许可](../licenses/)。
