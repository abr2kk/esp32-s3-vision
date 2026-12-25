# S3 Vision Studio 使用说明

[仓库首页与安装说明](../README.md) · [预编译包](../downloads/) · [固件构建](native/README.md)

## P6 示例版

**P6.4 阈值选择**　点击实时图像旁的「阈值选择」或按 Ctrl+T，拖动上下限滑块，左侧显示原图，右侧实时显示黑白结果。点击原图中的目标可定格取样，再微调并复制 `binary` 或 `find_blobs` 代码。见[调阈值操作步骤](docs/示例索引.md#阈值选择)。

P6.3 新增「示例 → 硬件控制」，含 10 个独立脚本。先看[接线表](docs/示例索引.md#硬件控制)，按需连接外设。仅「检测亮色块点灯」同时显示实时画面，其余九项在串口终端查看输出。沿用 P6 固件，无需重新烧录。

相机示例和「新建」脚本相对原始预览上下翻转，左右不变。按 Ctrl+N 载入[新建模板](templates/new.py)，在压缩前添加算法。将 `sensor.set_vflip(False)` 改成 `sensor.set_vflip(True)` 可恢复固件默认方向。打开已有文件时不改写代码。

解压 Windows 包后双击 Start.cmd 打开 P6 示例版。按 Shift+F5 停止预览，从「示例」选择分类和脚本，再按 F5 运行。全部 51 个 Image 方法均有独立示例，另有相机设置、结果读取和综合应用。见 [96 个示例的分类索引与源码](docs/示例索引.md)。

## P6 合并版

连接原生 USB，双击解压目录里的 Start.cmd。进入 Studio P6 后先按 Shift+F5 停止，再从「示例」菜单选 [板上绘制](examples_p6/03_draw.py)、[自动阈值](examples_p6/04_otsu.py)、[LAB 色块](examples_p6/05_blobs.py) 或 [滤波及形态学](examples_p6/06_filters.py)，按 F5 运行。示例均为临时脚本。JPEG 直接预览保留，处理像素请选灰度或 RGB565。实物色块需要按光照调整 LAB 阈值。

详见 [API 参数和限制](docs/API参考.md) 与 [实板测试记录](docs/测试记录.md)。P6 使用同一应用分区及 VFS，更新时仅写应用文件。源码版可从本目录运行 `.venv\Scripts\python.exe studio.py --preview`，用 build.ps1 构建独立上位机。

## P2 原生图像固件

P2 沿用 Studio P1。连接后先停止预览，打开 [01_image.py](examples_p2/01_image.py) 并按 F5。板上把中心区域缩放为 64 × 48 灰度图并标记中心。临时运行不会替换板上的 main.py。图像构造、像素、转换和存盘用法见 [API 参考](docs/API参考.md)。

## 相机与上位机

[全部相机 API 和示例](docs/API参考.md) · [开发计划](docs/开发计划.md) · [构建说明](native/README.md) · [实测记录](docs/测试记录.md)

1. 将数据线接到原生 USB / OTG 口，双击解压目录里的 Start.cmd，启动 **S3 Vision Studio** 并高速预览 320 × 240 中心视野 JPEG。CH343 用于烧录和串口测试。
2. 点击停止，选择 [示例](examples_p1) 中的灰度、RGB565 彩条或中心裁剪，再点击运行。程序在 ESP32-S3 执行，电脑接收图像。临时运行不写 main.py。
3. P1 直接使用 [固件内的 sensor 模块](native/sensor.c)，不上传旧 sensor.py。旧版 Studio 窗口请保持断开。板上只有一个应用，旧版切换脚本不再适用。

想看最高帧率，请在新版固件中选 [高速彩色 · 曝光与帧率](examples_p1/06_speed.py)。默认用 QQVGA，改为 QVGA 可预览 320 × 240。高速模式缩小视野，弱光下会更暗。要恢复完整视野，请选 [彩色预览 · 320 全视野](examples_p1/07_full.py)。两种模式默认都不限速。

[高速灰度示例](examples_p1/05_fast.py) 为 Studio 专用。设置 GRAYSCALE 和 QQVGA 后调用 `sensor.set_fast_grayscale(True)`，通过 OV3660 只读取中心 1024 × 768 区域，输出 160 × 120。需要充足光照。示例每 10 帧发送 1 帧，终端 FPS 统计采集循环，窗口 FPS 统计上位机处理的图像。关闭高速模式或切换分辨率、格式可恢复普通读出。

裁剪支持灰度和 RGB565，按原始分辨率采集后在板上复制选区。JPEG 仅支持整帧。支持自动增益、曝光和白平衡开关，以及手动微秒曝光。指定 dB 或 RGB 增益会报错。图像算法移植进度见测试记录。

## 历史多分区版使用说明（仅供查阅）

以下内容仅描述旧版工程。不要对 P1～P6 执行以下切换或烧录步骤。仓库版已禁用旧切换脚本，不再自动上传 sensor.py。历史固件二进制请从上游版本页获取。

旧版本曾部署到这块 ESP32-S3 N16R8 + OV3660。MicroPython 在板上采集图像、计算色块和运动位置。Windows 上位机通过 USB 发送脚本，显示图像、标记、帧率和串口输出。使用时无需 Wi-Fi。

## 第一次使用

1. 数据线接开发板原生 USB / OTG 口。实测为 COM13，软件自动识别本板。已打开上位机时直接使用当前窗口。
2. 双击 `Start.cmd` 自动连接并开始 320 × 240 彩色预览。若只想打开编辑器，双击 `dist\S3Vision\S3Vision.exe`，再按「连接」。保留同目录的 `_internal` 文件夹。
3. 按 **Shift+F5** 停止。左侧「示例」选择脚本，按 **F5** 在板上运行。鼠标移到图像上可查看像素，点击「保存帧」可保存带标记的 PNG。
4. 停止后，在串口终端输入 `print(6 * 7)` 并回车，可直接执行一条 Python 语句。脚本的 print 输出与报错也在此处显示。

**脚本保存方式**  
Ctrl+O 和 Ctrl+S 操作电脑文件。F5 临时运行，保留原开机脚本。「读取板端」读取板上的 `main.py`。点击「保存到板上」并确认会写入 `main.py`，原文件如有改动会备份为 `main.py.bak`。关闭上位机后复位即可独立运行。连接上位机会中断正在执行的脚本，并在需要时同步 `sensor.py`。独立运行时算法仍在板上执行，`img.show()` 需要上位机启动的传图会话才能显示。

## 示例和实测速度

| 示例 | 格式 | 分辨率 | 上位机实测帧率 |
| --- | --- | --- | --- |
| 彩色预览 | JPEG | 320 × 240 | 28.1 FPS |
| 亮区定位 | 灰度 | 160 × 120 | 8.2 FPS |
| 红色追踪 | RGB565 | 160 × 120 | 4.2 FPS |
| 运动检测 | 灰度帧间差分 | 160 × 120 | 8.1 FPS |

以上为同一块实板通过 USB 在 Qt 界面测试中测得的速度。光照、JPEG 大小、目标数量、输出内容都会影响帧率。红色追踪用已知色块和摄像头内置彩条验证，实际物体请按光照调整阈值。运动检测示例使用帧间差分，原高速光流程序另行保留。

## 编写脚本

```python
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.skip_frames(time=400)

while True:
    img = sensor.snapshot()
    blobs = img.find_blobs([(155, 255)], pixels_threshold=40)
    if blobs:
        b = blobs[0]
        img.draw_rectangle(b.rect())
        img.draw_cross(b.cx(), b.cy())
    img.show()
```

- `board/sensor.py` 实现部分 OpenMV 风格接口。请使用本项目上位机，未实现完整 OpenMV 固件、IDE 协议或全部图像算法。
- 尺寸支持 QQVGA、QVGA、VGA。预览优先用 JPEG。需要 `get_pixel` 或 `find_blobs` 时选 GRAYSCALE 或 RGB565。用 `set_hmirror(True)` 或 `set_vflip(True)` 调整方向。
- 灰度阈值用 (低, 高)，彩色阈值用 (R低, R高, G低, G高, B低, B高)，范围 0～255。OpenMV 的 LAB 参数需要转换。红色示例用 (110, 255, 0, 100, 0, 100)。
- 色块采用四邻域连通分析，最多保留 64 个合格区域。位置和面积由板端计算，矩形与十字由电脑叠加显示，原始像素保持不变。
- 下一次拍摄会复用摄像头缓冲区。要保留上一帧请先执行 `prev = bytes(img.data)`。传图时程序会临时调整 UART0 分频，请避免同时操作 UART0，正常停止会恢复分频。

## 切换到原来的程序

关闭上位机和其他串口工具，把数据线换到 **CH343 串口**，双击下表对应脚本，等脚本成功结束再拔线。切回 MicroPython 后，将线换回 **原生 USB / OTG 口** 再启动上位机。

| 启动脚本 | 用途 |
| --- | --- |
| `Preview.cmd` | 原 320 × 240 Wi-Fi 浏览器预览 |
| `YOLO.cmd` | 原 80 类 YOLO |
| `Flow.cmd` | 原高速光流 |
| `MicroPython.cmd` | 本项目的 MicroPython |

一次只运行一个程序。MicroPython 模式下原来的 Wi-Fi 图传服务暂停。切换脚本检查本板和分区表后仅写入启动选择区，依赖本机 esptool、Python 环境、固件及私有备份。若提示端口不可用，先检查接口、数据线和是否已有另一个窗口占用串口。

## 固件与维护

采用 [micropython-camera-API v0.8.0](https://github.com/cnadler86/micropython-camera-API/releases/tag/v0.8.0) 的 FREENOVE_ESP32S3_CAM 预编译 MicroPython 1.29.0 应用。保留原引导程序和三个旧应用，使用原空闲区域新增 2 MiB 的 mpy 分区（0xC20000）和 1.875 MiB 的 vfs 分区（0xE20000）。`layout.py` 根据本板的备份和指定固件校验并生成分区文件。

**以下为旧版安装记录，已被 P0 替代。** 日常切换只用上方四个脚本。不要重复运行 Install、直接从地址 0 烧入整包、全片擦除或用旧安装脚本覆盖分区表。`private/before-mpy.bin` 是改动前的 16 MiB 完整备份，可能包含网络凭据，请妥善保管，勿外传。维护选项 `switch.ps1 -Mode RestoreLayout` 会恢复旧分区表和原预览启动项，之后新增分区将无法通过上述脚本直接启动。

## 开发与复测

在本目录下运行。先退出打包程序，避免串口或文件被占用。源代码运行与打包程序各自读取所在目录的 board 和 examples，修改源文件后需重新打包才会应用到 exe。

```powershell
.\.venv\Scripts\python.exe studio.py --preview
.\.venv\Scripts\python.exe test_device.py
.\.venv\Scripts\python.exe test_studio.py
.\build.ps1
```

测试脚本需要实板，会中断当前运行的程序。开发环境为 Python 3.12，依赖见 `requirements.txt`。
