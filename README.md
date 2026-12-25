# ESP32-S3 Vision

在 ESP32-S3 N16R8 + OV3660 上运行 MicroPython 视觉脚本。P6 固件把相机驱动和图像算法编译到板端，Windows 上的 S3 Vision Studio P6.4 负责编辑脚本、USB 预览、阈值选择和串口调试。接口参考 OpenMV，具体支持范围见 [API 手册](s3-vision/docs/API参考.md)。

[Windows 上位机](downloads/S3VisionP6_4-Windows.zip) · [96 个示例](downloads/S3VisionP6_4-Examples.zip) · [P6 固件与校验值](downloads/) · [开发计划](s3-vision/docs/开发计划.md) · [实测记录](s3-vision/docs/测试记录.md)

## 第一次使用

1. 确认板型、摄像头引脚、16 MiB Flash 和 8 MiB Octal PSRAM 与[固件工程](s3-vision/native/)一致。已安装 P6 可直接使用 Studio。首次安装或升级请先看[镜像说明](downloads/README.md)。
2. 下载 Windows ZIP，完整解压，保留同目录下的 dist 文件夹。使用原生 USB / OTG 口连接板子，关闭占用该串口的软件，再双击 Start.cmd。打开串口会中断板上正在运行的脚本。CH343 口主要用于烧录和板端测试。
3. 按 Shift+F5 停止，打开「示例 → 相机预览 → 灰度预览 · 原始数据」，按 F5 临时运行。点击「阈值选择」或按 Ctrl+T，在左侧点选目标，再调滑块，让右侧目标为白色、背景为黑色。选择「复制 binary」或「复制 find_blobs」后粘贴到采集循环中。
4. 调彩色阈值时选「LAB 调色 · RGB565 原图」。JPEG 压缩可能改变取样值。也可以直接启动 dist 下的 EXE，离线打开 PNG 或 JPEG。详见[取样与反选](s3-vision/docs/示例索引.md#阈值选择)。

![用合成 RGB565 色表演示 LAB 阈值调节](s3-vision/docs/threshold-lab.png)

仓库版按原生 USB VID/PID 303A:4001 枚举设备，连接后核对 MicroPython、mpy 分区和 S3 Vision 板名。请只接目标板，或在 PowerShell 设置 `$env:S3_VISION_PORT='COM13'` 后从该终端启动。端口号按实际情况替换。

## 资料索引

| 目录 | 内容 |
| --- | --- |
| [s3-vision](s3-vision/) | Studio 源码、快捷键、相机设置和上位机测试 |
| [native](s3-vision/native/) | P6 原生 C 模块、板级配置、分区表、依赖版本、构建和板端测试 |
| [示例索引](s3-vision/docs/示例索引.md) | 14 类示例，覆盖 51 个 Image 方法、相机控制、硬件操作和应用 |
| [硬件接线](s3-vision/docs/示例索引.md#硬件控制) | GPIO、ADC、PWM、UART、I²C、SPI 等示例及引脚说明 |
| [esp32s3-cam](esp32s3-cam/) | 独立 Wi-Fi 图传、网页预览和板端 YOLO11n INT8 80 类检测 |
| [esp32s3-flow](esp32s3-flow/) | 独立稀疏光流、四档采集、浏览器显示和性能测试 |
| [licenses](licenses/) | 第三方组件的许可与说明 |

**固件选择**　Wi-Fi 图传、YOLO 和光流是独立项目。P6 使用单应用布局，不能直接用旧多分区脚本切换。仓库保留旧布局和切换代码供查阅，禁用了依赖原设备和私有备份的写入入口。历史相机接口资料位于 [firmware](s3-vision/firmware/)，当前固件请从 [downloads](downloads/) 获取。

**本地配置**　Wi-Fi 工程按[模板](esp32s3-cam/CameraWeb/secrets.example.h)分别创建 esp32s3-cam/CameraWeb/secrets.h 或 esp32s3-flow/private/secrets.h。请使用自己的网络和随机查看密钥，仅在可信局域网使用 HTTP。仓库不含设备备份、真实拍摄画面、个人凭据、虚拟环境、编译缓存或 YOLO 权重。模型下载与校验见 [components.py](esp32s3-cam/edge/components.py)。

## 从源码运行

在 Windows PowerShell 中使用 Python 3.12 x64，工作目录为本仓库根目录。

```powershell
Set-Location s3-vision
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py
```

以下测试在电脑上运行，无需接板。硬件控制测试使用模拟外设。独立 Windows 版和示例包由最后两行生成到 dist。

```powershell
.\.venv\Scripts\python.exe test_examples.py
.\.venv\Scripts\python.exe test_threshold.py
.\.venv\Scripts\python.exe test_hardware.py
.\.venv\Scripts\python.exe test_p1_host.py
.\build.ps1
.\.venv\Scripts\python.exe package.py
```

固件需要独立的 ESP-IDF、交叉编译工具链和 Python 环境，见 [P6 构建说明](s3-vision/native/README.md#构建)。实板测试前先断开 Studio。测试脚本可能重启板子或临时接管摄像头，请先阅读相应脚本。
