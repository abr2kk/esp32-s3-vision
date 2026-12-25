# S3 Vision 单应用固件 P6

[相机 API](../docs/API参考.md) · [开发计划](../docs/开发计划.md) · [测试记录](../docs/测试记录.md)

本目录用于源码构建、离线校验和实板验收。适用 ESP32-S3 N16R8 + OV3660。上位机使用 Studio P6，旧版多分区脚本仅作留档。**整片镜像从地址 0 写入会覆盖所有旧应用、设置和用户文件。烧录前请自行保存需要的数据。**

## P3～P6 合并版更新和复测

- [vision_ops.h](vision_ops.h) 通过 vision_image.c 注册板端算法，build.ps1 在构建前运行 lab_table.py。电脑端在本目录执行 `python -m unittest test_pack test_reference test_p6`，要求 Pillow。固件编译成功后再验包。
- 只更新已经迁移到本项目单应用分区的同一设备。核实板号、安全配置、分区表及 SHA-256 后，CH343 上运行 `esptool --chip esp32s3 --port COM12 --baud 921600 write-flash 0x10000 out/s3-vision-p6-app.bin`。不要向 0x10000 写入整片镜像。
- `python run_board.py COM12 check_board.py tests/p3.py tests/p4.py tests/p5.py tests/p6.py tests/p6_edges.py tests/p6_gc.py tests/p6_live.py` 依次验证四阶段、异常边界、内存回收和采集。p3.py 只在文件名未被占用时创建并删除临时 PGM 文件。全流程保留 main.py。
- 改接原生 USB 后运行下方 P2 两个 USB 测试，再从上一级目录执行 `.\test_p1_usb.ps1 -P6`，覆盖相机与 P2～P6 菜单示例。上位机 P6 从上一级目录的 build.ps1 构建，固件从本目录的 build.ps1 构建。
- `python archive.py` 输出 固件源码包 `out/s3-vision-p6.zip`，包含固件、应用、分区表、接口文档、上位机源码和测试。依赖源码由 prepare.py 按锁定清单获取。

## P2 更新和复测

- [vision_image.c](vision_image.c) 实现 image.Image、像素、裁剪和缩放、格式转换、JPEG 压缩及文件保存。参见 [API](../docs/API参考.md) 和 [示例](../examples_p2/01_image.py)。
- 旧构建目录请确认 work/b/sdkconfig 禁用 CONFIG_JD_USE_ROM，板级默认配置已关闭该选项。S3 旧 ROM 解码器不能读回单通道 JPEG。
- 先运行 `python -m unittest test_pack test_reference`。有桌面 C 编译器时还可运行 `cc test_pixels.c -o test_pixels` 后执行生成的程序。
- CH343 接线时运行 `python run_board.py COM12 tests/pixels.py tests/colors.py tests/transform.py tests/compress.py tests/save.py tests/live_image.py tests/image_gc.py`，根据设备调整串口。断开 Studio 并改接原生 USB 后依次运行 `python usb_image.py` 和 `python usb_bars.py`，检查图像处理示例与两种视野的 QQVGA 彩条，需要 pyserial 与 Pillow。测试不改 main.py。

## P1 采集与应用区更新

- [sensor.c](sensor.c) 作为 MicroPython 用户 C 模块编入应用，复用 camera API 与 esp32-camera。图像像素由 MicroPython GC 独立管理，原始图像可通过 memoryview 只读访问，img.show() 是 Studio 图传扩展。查看 [P1 示例](../examples_p1)。
- P0 的分区表已经迁移完成。核对设备、分区和校验值后，仅将 out/s3-vision-p6-app.bin 写至 0x10000，保留文件系统。完整镜像仅用于从头安装。分区表另存为 out/s3-vision-p6-partitions.bin。
- CH343 连接时，在本目录运行以下命令。每个脚本前执行软复位，脚本通过串口在内存执行。reboot.py 故意保持摄像头打开，须在它之后继续执行其他脚本以验证清理。

```powershell
..\.venv\Scripts\python.exe run_board.py COM12 check_board.py tests/reboot.py tests/reboot.py tests/capture.py tests/window.py tests/controls.py tests/fast.py tests/bars.py tests/timing.py tests/bench.py tests/rates.py
```

- 原生 USB 连接且 Studio 已断开时，端口名可用 usb。用 `..\.venv\Scripts\python.exe usb_rates.py` 测量电脑接收并解码 JPEG 的帧率。上位机测试从上级目录运行 `.venv\Scripts\python.exe test_device.py` 和 `.venv\Scripts\python.exe test_studio.py --bench`。

## 构建

在 Windows 的本目录打开 PowerShell。使用 Python 3.12 x64、Windows tar.exe、Arduino ESP32 包中的 esp-x32 2601（GCC 14.2.0_20260121）、PlatformIO 的 CMake 3.30.2、Ninja、ESP32 ULP 工具和 ROM ELF。具体搜索路径见 [build.ps1](build.ps1)。首次准备需要联网，已有 work/venv 可跳过前两行。

```powershell
..\.venv\Scripts\python.exe -m venv work\venv
.\work\venv\Scripts\python.exe -m pip install -r requirements.txt
pwsh -NoProfile -File .\build.ps1
.\work\venv\Scripts\python.exe -m unittest -v test_pack
```

- [sources.json](sources.json) 记录上游地址和 23 个归档的 SHA-256。[prepare.py](prepare.py) 校验缓存、解包，显式声明 USB、mDNS、相机和 JPEG 依赖，适配晶振设置、错误字符串配置和无 Git 元数据的源码包。
- [qstr.cmake](qstr.cmake) 与 [qstr.py](qstr.py) 用参数文件解决 Windows 命令过长问题，继续使用 MicroPython 原有的字符串表生成器。工具以源码包版本为准。构建日期和路径可能影响二进制散列。
- work 是本机缓存。源包散列仅校验归档，已解包的源码复用本地修改。需要彻底复建时，在新目录复制本目录中除 work、out、__pycache__ 外的文件，使用 Python 3.12 创建全新环境。更改板级配置后用空的 work/b 构建，避免沿用旧 sdkconfig。
- [pack.py](pack.py) 检查目标芯片、Flash 容量、分区、应用大小、镜像散列和摄像头、USB 符号，输出 out/s3-vision-p6-16MiB.bin 和同名 .sha256 文件。只有构建和测试都成功才使用本次产物。
- 已编入 camera 原生模块。摄像头引脚取 FREENOVE_ESP32S3_CAM，与原脚本一致。P6 已内置 sensor 和 image 模块。见 [API 参考](../docs/API参考.md)。

## 16 MiB 布局

以 [partitions.csv](board/partitions.csv) 和生成的 work/b/flasher_args.json 为准。所有间隙和初始数据区填充 0xFF。

| 起点 | 容量 | 内容 |
| --- | ---: | --- |
| 0x000000 | 32 KiB 预留 | 引导程序 |
| 0x008000 | 4 KiB 预留 | 分区表 |
| 0x009000 | 24 KiB | NVS |
| 0x00F000 | 4 KiB | PHY |
| 0x010000 | 8128 KiB | mpy，唯一的应用分区，无 OTA 备用槽 |
| 0x800000 | 8192 KiB | vfs，首次启动由 MicroPython 初始化 LittleFS2 |

## P0.3 迁移和恢复流程

1. 保存上位机编辑内容，导出板上用户文件，关闭占用串口的程序。用 CH343 口核对芯片标识、Flash 容量及安全配置。若有加密或安全启动，停止通用迁移流程，单独评估。
2. 可选备份（本次跳过）。在下载模式下，将地址 0 到 0xFFFFFF 完整读取两次，存入电脑 private 下不同的新文件。核对每份 16,777,216 字节、两份 SHA-256 相同，解析旧分区表，保留新备份和用户文件。旧的 before-mpy.bin 不能代替当时的备份。备份可能含有凭据，禁止提交或公开。
3. 确认迁移后，在下载模式擦除旧内容，写入已核验的整片镜像。保持下载模式，首次启动前读回比对。启动后 NVS 和文件系统会发生变化。原多应用切换脚本和旧分区安装工具不再适用。
4. 用原生 USB 直接进入 REPL，避免旧版 Studio 自动上传脚本。执行 [check_board.py](check_board.py)，核对固件身份、唯一应用、文件系统、摄像头模块导入、PSRAM 和临时文件读写。在软复位和断电重启后各复测，另用测试文件核验跨重启持久性并清理。记录日志后方可进入 P1。
5. 仅适用于迁移前已做完整备份的情况。本次无此备份，不能按此步骤回退到迁移前的最新状态。若启动或自检失败，重新进入下载模式，核对板卡和本次备份的散列。从地址 0 完整恢复迁移前的 16 MiB 备份，启动前读回核验，然后确认原启动项、用户文件和上位机连接正常。不要只恢复旧分区表。
