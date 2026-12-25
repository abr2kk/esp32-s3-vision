# S3 Vision P6 相机与图像 API 参考

P6.4 可按 Ctrl+T 打开[阈值选择](示例索引.md#阈值选择)，对照原图调节二值化效果，并复制适用于 `binary` 和 `find_blobs` 的阈值。

Studio P6.2 的新建模板和所有相机示例相对原始 P6 预览上下翻转，左右不变。固件复位默认开启垂直翻转。要复现新版方向，在设置采集模式后、预热前调用 `sensor.set_hmirror(False)` 和 `sensor.set_vflip(False)`。需要恢复原始方向时用 `sensor.set_vflip(True)`。

查看 [按功能和 API 名分类的可运行示例](示例索引.md)。在 Studio P6 示例版中按 Shift+F5 停止预览，从「示例」选择分类与脚本，再按 F5 运行。P6.3 新增 [硬件控制示例与引脚接线表](示例索引.md#硬件控制)。

适用 ESP32-S3 N16R8、OV3660 和 P6 固件。以 [sensor.c](../native/sensor.c) 导出表和 [板端测试](../native/tests) 为准。覆盖本项目的全部 `sensor`、`Image` 接口，末尾另列底层 `camera`。通用 MicroPython 标准库和历史多分区版 `sensor.py` 不在此列。后续规划见 [开发计划](开发计划.md)。

## 先运行一段

用原生 USB 口打开 [Studio P6](../Start.cmd)，停止预览，运行下面的脚本。想保留完整视野就把 `True` 换成 `False`。在普通 REPL 里 `show()` 默认不发图。

```python
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)
sensor.set_framerate(0)
sensor.skip_frames(20)
print(sensor.get_framerate(), sensor.get_exposure_us())
while True:
    sensor.snapshot().show()
```

- [启动预览](../examples_p1/01_preview.py) 用 320 × 240 中心高速模式。[普通彩色](../examples_p1/07_full.py) 保留 320 × 240 全视野。[高速彩色](../examples_p1/06_speed.py) 可直接改曝光和帧率。
- [灰度](../examples_p1/02_gray.py) 和 [彩条](../examples_p1/03_bars.py) 可访问原始字节。[裁剪](../examples_p1/04_window.py) 降低处理和传输量。[高速灰度](../examples_p1/05_fast.py) 每十帧显示一帧。

## 初始化与采集

下表和后续各表省略 `sensor.` 前缀。设置、等待、复位和关闭函数成功返回 `None`。布尔开关使用 `True` 或 `False`。除特别注明支持关键字的函数外，参数按位置传入。

| 调用 | 含义和返回值 | 用法 |
| --- | --- | --- |
| `reset()` | 释放相机并按默认配置重新打开。JPEG、QVGA、质量 82、完整视野、垂直翻转、自动曝光、不限速。保留 Studio 图传开关 | `sensor.reset()` |
| `shutdown()` | 释放相机和待发帧，保留配置。下次采集或访问硬件自动重开 | `sensor.shutdown()` |
| `snapshot()` | 阻塞获取可用帧，返回独立的 `Image`。双缓冲优先取新图，慢循环可能跳帧 | `img = sensor.snapshot()` |
| `skip_frames(n=None, time=None)` | 丢帧预热，`n` 是帧数，`time` 是毫秒，均可用关键字。都省略时 300 ms，同时传入时先满足的条件结束。0 不等待，负数报错。按整帧等待，可能超出时间 | `sensor.skip_frames(10)` 或 `sensor.skip_frames(time=500)` |
| `set_pixformat(fmt)` | `JPEG` 压缩彩色，`GRAYSCALE` 8 位灰度，`RGB565` 16 位彩色。格式改变后恢复完整视野和整帧 ROI | `sensor.set_pixformat(sensor.GRAYSCALE)` |
| `get_pixformat()` | 当前格式常量 | `sensor.get_pixformat() == sensor.JPEG` |
| `set_framesize(size)` | `QQVGA` 160 × 120，`QVGA` 320 × 240，`VGA` 640 × 480。总会重置 ROI，尺寸改变也会关闭高速模式 | `sensor.set_framesize(sensor.QVGA)` |
| `get_framesize()` | 未经软件裁剪的尺寸常量 | `sensor.get_framesize() == sensor.QVGA` |
| `width()`、`height()` | 计划输出的宽、高，单位像素，已考虑 ROI | `print(sensor.width(), sensor.height())` |
| `set_quality(q)` | JPEG 质量，整数 0～100，数值高通常文件更大。非 JPEG 时记住配置 | `sensor.set_quality(70)` |
| `set_windowing(w,h)`、`set_windowing(x,y,w,h)` | 两参数居中，四参数从左上角起算。也可传单个元组或列表。越界取交集，空区域报错。仅灰度和 RGB565 可裁剪，JPEG 只接受整帧 | `sensor.set_windowing((20,10,100,80))` |
| `get_windowing()` | 返回实际 `(x,y,w,h)`。重复设置同一尺寸可取消软件裁剪 | `print(sensor.get_windowing())` |

切换格式和尺寸时按需重开相机。先选格式和尺寸，再设置高速模式、ROI、曝光，最后丢掉过渡帧。`set_windowing` 在采集后按行复制，不能提高传感器读出速度。

## 速度和曝光

| 调用 | 行为 | 用法 |
| --- | --- | --- |
| `set_fast_mode(enable)` | S3 扩展。默认关闭。开启时从中心区域读出并缩放，改变视野。关闭恢复整幅读出 | `sensor.set_fast_mode(True)` |
| `get_fast_mode()` | 返回高速开关布尔值 | `print(sensor.get_fast_mode())` |
| `set_fast_grayscale(enable)` | 早期 S3 扩展，开启仅允许 `GRAYSCALE` + `QQVGA`，与高速开关共用状态 | `sensor.set_fast_grayscale(True)` |
| `set_framerate(fps)` | 整数帧率上限。0 或 `None` 取消限制，负数报错，高于硬件能力时按最高速度运行。改变每帧总行数，1 FPS 时必要时也加长行周期，不在循环中休眠 | `sensor.set_framerate(30)` |
| `get_framerate()` | 返回当前配置的理论帧率，单位 FPS，浮点数。计算依据为传感器时钟除以每行时钟数和每帧总行数。测实际吞吐用下方脚本 | `print(sensor.get_framerate())` |
| `set_auto_exposure(enable, exposure_us=None)` | 支持关键字。`True` 自动曝光，不同时传时长。`False` 关闭自动曝光，可给正整数微秒。省略时只切换开关，重新开机后不会恢复先前瞬时值 | `sensor.set_auto_exposure(False, exposure_us=3000)` |
| `get_exposure_us()` | 从 OV3660 的曝光寄存器读取，返回整数微秒。自动曝光时会随场景变化 | `print(sensor.get_exposure_us())` |

手动曝光按整行量化，限制在 1 行到当前帧长减 4 行。调速或切换模式后按原请求重新计算。需要较长曝光时先降低上限，例如 `sensor.set_framerate(20)` 后再设置 20000 µs。设置后用 `sensor.skip_frames(5)` 再读回。低照度下高速画面会变暗，增益打开时亮度也可能继续变化。限速和曝光请求保留到再次修改或 `reset()`。

| 高速输出 | 中心读出区域 | 水平和垂直保留比例 | 取消限速后 JPEG 单帧曝光上限约值 |
| --- | --- | --- | --- |
| QQVGA | 1024 × 768 | 50% | 10.71 ms |
| QVGA | 1280 × 960 | 62.5% | 15.79 ms |
| VGA | 1536 × 1152 | 75% | 21.46 ms |

QQVGA 高速模式仍输出 160 × 120。为避免旧版短行时序造成偏绿和闪烁，JPEG、RGB565 和灰度共用新的中心窗口。每行 26 µs，最短一帧 416 行，理论上限 92.46 FPS。若室内画面太暗，可用 `sensor.set_framerate(30)` 让相机有更长的曝光时间。用 `sensor.set_framerate(0)` 恢复不限速。

比例按 2048 × 1536 有效像素计算。完整视野 JPEG 三档的曝光上限约 35.83 ms。调整 JPEG 质量会影响细节和传输量。高速 VGA 预览受 USB 吞吐限制时，可试 `sensor.set_quality(45)`，速度优先可试 `sensor.set_quality(30)`，恢复默认用 `sensor.set_quality(82)`。降低质量不会提高传感器时序上限。

## 画面控制

本节函数均支持表中列出的关键字。设置会在相机重开时重放。`reset()` 恢复初始设置。

| 调用 | 含义和范围 | 用法 |
| --- | --- | --- |
| `set_auto_gain(enable, gain_db=-1, gain_db_ceiling=None)` | 自动增益开关。仅支持后两项默认值，无法指定 dB 或上限 | `sensor.set_auto_gain(False)` |
| `set_auto_whitebal(enable, rgb_gain_db=None)` | 自动白平衡开关。暂不能指定三通道增益 | `sensor.set_auto_whitebal(True)` |
| `set_brightness(brightness)` | 整数 −3～3，正值更亮 | `sensor.set_brightness(1)` |
| `set_contrast(contrast)` | 整数 −3～3，正值提高对比度 | `sensor.set_contrast(1)` |
| `set_saturation(saturation)` | 整数 −3～3，调整彩色饱和度 | `sensor.set_saturation(-1)` |
| `set_hmirror(enable)`、`get_hmirror()` | 水平镜像，读回布尔值 | `sensor.set_hmirror(True)`，`print(sensor.get_hmirror())` |
| `set_vflip(enable)`、`get_vflip()` | 垂直翻转，读回布尔值。本板默认翻转 | `sensor.set_vflip(False)`，`print(sensor.get_vflip())` |
| `set_colorbar(enable)` | OV3660 静态测试彩条，用于检查色序和裁剪。关掉恢复实景 | `sensor.set_colorbar(True)` |

## Image 与原始数据

P2 的原生图像实现见 [vision_image.c](../native/vision_image.c)。在 P1 上只能用传感器返回的图像读取元数据和预览。下列新增接口是 [OpenMV 5.0.1 Image](https://docs.openmv.io/v5.0.1/library/omv.image.Image.html) 的子集。

```python
import image
img = image.Image(160, 120, image.RGB565)
img.set_pixel(10, 20, (255, 0, 0))
print(img.get_pixel((10, 20)))                # (255, 0, 0)
print(img.get_pixel(10, 20, rgbtuple=False))  # 63488
```

| 接口 | 行为 |
| --- | --- |
| `image.Image(arg, height, pixformat, *, buffer=None, copy_to_fb=False)` | arg 为宽，宽高均为 1～2048 的整数，最多 307200 像素。默认黑底，传入 buffer 时复制等长原始数据。独立分配，仅支持 copy_to_fb=False。常量 `image.GRAYSCALE`、`image.RGB565`、`image.JPEG` 与 sensor 同名常量一致 |
| `img.get_pixel(x, y, rgbtuple=None)` | 横纵坐标从左上角 0 起，可传 (x,y)。越界返回 None。灰度默认返回 0～255，彩色默认返回 RGB 三元组。True 强制三元组，False 返回原始整数 |
| `img.set_pixel(x, y, pixel)` | 坐标也可合成一对。写灰度整数、RGB565 整数或 0～255 的 RGB 三元组，返回自身。越界忽略，颜色超范围报错。灰度采用 (77R + 150G + 29B) 右移 8 位。JPEG 不支持直接读写像素 |

### 裁剪、缩放、转换与压缩

| 调用 | 行为 |
| --- | --- |
| `img.copy(x_scale=None, y_scale=None, roi=None, rgb_channel=-1)` | 返回独立副本。JPEG 仅支持整帧原样复制 |
| `img.crop(roi=(x,y,w,h), copy=False)` | 保留矩形与图像相交的部分。无交集或非正宽高抛出 ValueError。用关键字传 roi |
| `img.scale(x_scale=None, y_scale=None, roi=None, rgb_channel=-1, *, copy=False)` | 先裁剪再按倍率缩放，使用最近邻。单独给一个倍率时两轴同倍率，负值沿对应轴翻转，尺寸按绝对倍率四舍五入 |
| `img.resize(width, height, copy=False)` | S3 扩展。指定目标宽高，不保持比例，适用灰度和 RGB565 |
| `img.to_grayscale(roi=None, copy=False)` | 彩色转灰度，也可解码相机 JPEG。rgb_channel 取 0、1、2 分别提取红、绿、蓝，默认 -1 按亮度计算 |
| `img.to_rgb565(roi=None, copy=False)` | 灰度扩展到三通道后量化，JPEG 解码为 RGB565。解码只支持本驱动支持的基线 JPEG |
| `img.compress(quality=90, *, copy=False)` | 板上软编码 JPEG。质量 1～100，越高通常保留越多细节。sensor.set_quality 另支持 0，二者独立。已有 JPEG 直接保留原数据，copy=True 时复制 |

`crop`、`to_grayscale`、`to_rgb565` 的完整参数顺序与 `scale` 一致。传 rgb_channel 且输出彩色时，所选通道作为灰度扩展到 RGB565。倍率默认为 1，ROI 默认为全图。JPEG 如需裁剪或缩放，先转为原始格式，也可在转换时同时传入 ROI、倍率。尺寸限制同构造函数。

除 `copy` 始终分配独立图像外，上表默认更新并返回自身。传 `copy=True` 保留原图。更新时先分配新缓冲区，旧 memoryview 仍指向旧数据。JPEG 解码还需要完整彩色临时帧。内存紧张时优先用小尺寸原始图，避免长时间保留历史视图。

```python
import image
img = image.Image(160, 120, image.RGB565)
img.set_pixel(80, 60, (255, 0, 0))
part = img.copy(roi=(40, 30, 80, 60))
print(part.to_grayscale().get_pixel(40, 30))  # 76
part.resize(40, 30)
jpeg = part.compress(quality=85, copy=True)
print(jpeg.size())
```

### 保存到板上文件系统

`img.save(path, roi=None, quality=50)` 返回原图对象，保存不改变源图。路径须带扩展名，同名文件会覆盖。灰度图可保存为二进制 .pgm，RGB565 可存为 .ppm，二者均可存为 .jpg 或 .jpeg。JPEG 对象直接保存原始码流，不重新压缩。要裁剪已有 JPEG 或改变质量，请先解码。质量范围同 `compress`。不支持的格式抛出 ValueError，文件系统错误抛出 OSError。内部 Flash 不宜逐帧写入。

```python
import image
img = image.Image(160, 120, image.GRAYSCALE)
img.set_pixel(60, 40, 180)
img.save("sample.pgm", roi=(40, 30, 80, 60))
img.save("sample.jpg", quality=85)
```

在 Studio 打开 [01_image.py](../examples_p2/01_image.py) 即可试用板上裁剪、缩放、灰度转换和逐像素标记。Studio 预览最大 640 × 480，每帧最多 614400 字节。用 `img.show()` 显示处理结果时，优先在采集对象上原地处理，避免源图自动发送。

### 采集帧与预览

`img = sensor.snapshot()` 返回内置的 `image.Image`。也可直接创建图像。保留旧帧引用会占用内存，后续采集不会覆盖它。

| 调用 | 返回值或行为 | 用法 |
| --- | --- | --- |
| `img.width()`、`img.height()` | 这帧的实际宽和高，像素 | `print(img.width(), img.height())` |
| `img.format()` | 这帧的格式常量 | `img.format() == sensor.RGB565` |
| `img.size()` | 数据字节数。灰度为宽 × 高，RGB565 为其两倍，JPEG 长度随内容而变 | `print(img.size())` |
| `memoryview(img)` | 无额外像素拷贝的只读视图。按行排列，灰度每像素 0～255，RGB565 高字节在前，JPEG 是压缩字节流 | `buf = memoryview(img)` |
| `img.show()` | S3 扩展。图传启用时立即发送，返回原对象。重复调用会重复发送 | `sensor.snapshot().show()` |

```python
import sensor
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_windowing(80, 60)
sensor.skip_frames(8)
img = sensor.snapshot()
buf = memoryview(img)
pixel = (buf[0] << 8) | buf[1]
print(pixel >> 11, (pixel >> 5) & 63, pixel & 31)  # 左上角 R5 G6 B5
sensor.shutdown()
```

## P3～P6 原生算法通用规则

Studio P6 的「示例」菜单包含以下四个脚本。先停止已有预览，选示例后按 F5。完整签名以本页为准，参考 [OpenMV Image 5.0.1](https://docs.openmv.io/v5.0.1/library/omv.image.Image.html) 的常用子集。以下 36 个图像方法在板上执行，要求 GRAYSCALE 或 RGB565。若采集 JPEG，先调用 `img.to_rgb565()` 或 `img.to_grayscale()`。除查询与明确指定复制的操作外，方法都原地修改并返回自身，可连写。超出支持范围的参数会报错。

- 坐标从左上角 (0,0) 起，x 向右、y 向下。ROI 用 (x,y,w,h)，超界取交集，空交集报错。mask 为同尺寸原始图像，仅修改非零位置。滤波仍可读取周围未选中像素。
- color 默认为白。灰度为 0～255，彩色用 (r,g,b) 或 RGB565 打包整数。阈值是元组组成的列表，每组灰度 (低,高) 或彩色 (L低,L高,a低,a高,b低,b高)，包含端点，端点写反自动交换。L 范围 0～100，a 和 b 各 −128～127，最多 30 组。按 sRGB、D65、CIELAB 计算 RGB565 查表值，边界可能与其他相机或 OpenMV 的量化值不同。
- 多阈值取并集，invert 对并集取反。结果对象用方法读取，也可按位置索引和切片。暂未实现 OpenMV 所有类型名、迭代协议和可选参数。

## P3 板上绘图

[03_draw.py](../examples_p6/03_draw.py) · [原生实现](../native/vision_draw.h)。前七个方法可将位置参数合并为元组，例如 `img.draw_rectangle(b.rect())`、`img.draw_cross((40,30))`。超出图像的绘制部分被裁掉。线宽 1～64，轮廓向内绘制，直线使用方形笔刷。

| 用法 | 含义 |
| --- | --- |
| `img.draw_line(x0,y0,x1,y1,color=None,thickness=1)` | 两端点之间画线，包含端点 |
| `img.draw_rectangle(x,y,w,h,color=None,thickness=1,fill=False)` | 左上及正宽高，fill 为真时填满 |
| `img.draw_circle(x,y,radius,color=None,thickness=1,fill=False)` | 圆心、非负半径 |
| `img.draw_ellipse(cx,cy,rx,ry,rotation,color=None,thickness=1,fill=False)` | 中心、两半轴、顺时针角度数 |
| `img.draw_cross(x,y,color=None,size=5,thickness=1)` | 交叉中心到各端点距离为 size |
| `img.draw_arrow(x0,y0,x1,y1,color=None,thickness=1)` | 箭头指向第二个端点 |
| `img.draw_string(x,y,text,color=None,scale=1,x_spacing=0,y_spacing=0)` | 5×7 点阵，整数倍率 1～32，支持换行、数字、英文字母和常用标点，小写显示为大写，缺字显示问号，无汉字及字体旋转 |
| `img.draw_image(image,x=0,y=0,x_scale=1,y_scale=1,roi=None,rgb_channel=-1,alpha=255,mask=None)` | 取源图 ROI，用最近邻缩放，负倍率翻转，通道 −1 表示全部，0～2 表示红绿蓝。alpha 0 全透明、255 全覆盖。mask 使用目标图坐标，无调色板和自定义变换 |

## P4 统计、阈值与运算

[04_otsu.py](../examples_p6/04_otsu.py) · [原生实现](../native/vision_stats.h)

- `img.get_histogram(thresholds=None,invert=False,roi=None,bins=-1,l_bins=-1,a_bins=-1,b_bins=-1,difference=None)` 返回归一化频数。可传同尺寸同格式的 difference，先计算逐通道绝对差。bins 为 2～256，−1 使用默认，分通道设置优先。灰度默认 256 箱，LAB 为 101、256、256 箱。灰度读 `hist.bins()`，彩色读 `hist.l_bins()`、`hist.a_bins()`、`hist.b_bins()`。空样本返回全零，建议先确认频数和大于零。
- `hist.get_threshold()` 返回最大类间方差法 Otsu 阈值，多个并列取较低值。常量图返回其值。`hist.get_percentile(p)` 返回分位点，p 为 0～1。灰度用 `value()`，彩色用 `l_value()`、`a_value()`、`b_value()`。缩减箱数会引入量化误差。
- `img.get_statistics(thresholds=None,invert=False,roi=None,bins=-1,l_bins=-1,a_bins=-1,b_bins=-1,difference=None)` 与 `hist.get_statistics()` 都返回统计对象。索引顺序为 `mean()` 均值、`median()` 中位数、`mode()` 众数、`stdev()` 总体标准差、`min()` 最小、`max()` 最大、`lq()` 下四分位、`uq()` 上四分位。彩色依次用 l_、a_、b_ 前缀，如 `s.l_mean()`、`s.a_min()`、`s.b_max()`。统计按箱中心还原并取整。
- `img.binary(thresholds,invert=False,zero=False,mask=None,to_bitmap=False,copy=False)` 命中为白，其余为黑。zero 为真时仅把命中点清零。copy 为真时返回新图。保持原像素格式，不支持 to_bitmap=True。`img.invert()` 翻转每一位。
- `img.difference(image,mask=None)` 绝对差，`img.add(image,mask=None)` 饱和相加，`img.sub(image,mask=None)` 饱和相减，按通道计算。`img.b_and(image,mask=None)`、`img.b_or(image,mask=None)`、`img.b_xor(image,mask=None)` 分别按位与、或、异或。image 可为同尺寸同格式图或常量颜色。
- `img.get_similarity(image,dssim=False)` 比较同尺寸同格式两图的亮度，使用不重叠 8×8 块和边缘残块计算 SSIM。相同图像接近 1，dssim 为真时返回 (1−SSIM)/2。用 `mean()`、`stdev()`、`min()`、`max()` 查看各块汇总。无缩放和调色板选项。

## P5 色块

[05_blobs.py](../examples_p6/05_blobs.py) · [原生实现](../native/vision_blobs.h)

`img.find_blobs(thresholds,invert=False,roi=None,x_stride=2,y_stride=1,area_threshold=10,pixels_threshold=10,merge=False,margin=0)` 返回色块列表，找不到则为空。步长 1～2048 只跳过种子，连通区域按四邻域完整遍历。小目标建议两个步长均为 1。外框面积和实际像素数分别达到下限才能保留。merge 开启时反复合并相交框，margin 以像素调整相交条件，可为负。两个框中间正好有 2 列空白时，margin 为 3 可合并。

- 前十个字段依次是 `x()`、`y()`、`w()`、`h()`、`pixels()`、`cx()`、`cy()`、`rotation()`、`code()`、`count()`。分别为外框、像素数、取整质心、主轴弧度、阈值位标志及合并前区域数。首组阈值对应 1，第二组对应 2，以此类推，合并时按位或。重叠阈值优先第一组，反选时统一编码 1。
- `rect()` 返回外框四元组，`area()` 为宽乘高，`density()` 为像素数除以外框面积，`cxf()`、`cyf()` 为浮点质心。`rotation_rad()` 同 rotation，`rotation_deg()` 为角度数。按二阶中心矩计算，近圆形目标方向不稳定。`roundness()` 为较小与较大主轴方差之比，`elongation()` 为 1 减圆度。
- 无回调和投影直方图。最多保留 4096 个区域，大图还受堆空间限制。建议先在目标 ROI 上用 get_statistics 读 LAB 再定阈值。示例颜色适用于本板测试彩条，实物需按光照调整。

## P6 增强、滤波与校正

### 灰度高斯与均值加速版

`img.gaussian(3)` 表示半径 3，对应 7×7。3×3 写作 `img.gaussian(1)`，两者平滑程度不同。加速版在灰度图的半径 1～5 上使用分离计算，边缘仍复制最近像素。使用默认参数、无掩膜、不做自适应阈值时，`mean` 和 `gaussian` 自动进入这条路径。彩色、掩膜、锐化、自定义缩放或偏移等仍走通用算法。中值与双边滤波不在此次提速范围。

[实现](../native/vision_smooth.h) 使用整数累加，最后一次四舍五入。高斯核半径为 5 时，原通用浮点累加在舍入临界处可能相差 1 个灰度级。宽度 w、半径 r 时工作区为 4×(w+2r)+(r+1)×w 字节，无需另一整帧。

在 Studio 按 Ctrl+O 打开 [gaussian_preview.py](../examples_fast/gaussian_preview.py)。示例默认保留完整视野。需要更高的采集上限时可以设置 `FAST = True`，视野会缩窄。默认仅在发送前做有损 JPEG 压缩。要在电脑上检查精确的灰度值，请设 `JPEG = False`。原地压缩后图像变成 JPEG，像素运算请放在压缩前。

```python
import sensor
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.skip_frames(15)
while True:
    img = sensor.snapshot()
    img.gaussian(3)
    img.compress(quality=80).show()
```

### 滤波参数

[06_filters.py](../examples_p6/06_filters.py) · [原生实现](../native/vision_filters.h)

- `img.gamma_corr(gamma=1,contrast=1,brightness=0)` 对归一化值取 1/gamma 次幂，再乘对比度、加亮度并截断。gamma 必须大于零。`img.histeq(adaptive=False,clip_limit=-1,mask=None)` 对选中像素做全局直方图均衡，彩色按 RGB 通道独立均衡，可能改变色相。暂不支持自适应或裁剪限制。
- 以下滤波方法 size 是半径 1～5，核边长为 2×size+1，边界复制最近像素。表中 ... 表示公共尾部参数 `threshold=False,offset=0,invert=False,mask=None`。threshold 为真时，原亮度大于滤波亮度减 offset 则置白，否则置黑。invert 反转判断。mul 为乘数，add 为偏移，结果饱和到 0～255。

| 用法 | 含义 |
| --- | --- |
| `img.mean(size,...)` | 邻域均值 |
| `img.median(size,percentile=0.5,...)` | 分位滤波，0～1，默认中值 |
| `img.gaussian(size,unsharp=False,mul=1,add=0,...)` | 归一化二项式高斯近似，unsharp 使用两倍原值减平滑值 |
| `img.bilateral(size,color_sigma=0.1,space_sigma=1,...)` | 双边保边滤波，正的亮度和空间标准差分别相对 255 和核半径 |
| `img.laplacian(size,sharpen=False,mul=1,add=0,...)` | 中心为核元素数减一，其余为 −1，sharpen 叠加原值 |
| `img.morph(size,kernel,mul=1,add=0,...)` | 按行给出完整一维核，直接点乘，不自动归一化。例如 3×3 均值用 kernel=[1]*9、mul=1/9 |

形态学的公共尾部为 `threshold=None,mask=None`，size 为 1～7。默认以每通道最小值腐蚀、最大值膨胀。指定 threshold 时不计中心，按亮度 128 分出亮邻居和暗邻居，暗邻居数超过门限则腐蚀置黑，亮邻居数超过门限则膨胀置白。

- `img.erode(size,...)` 腐蚀，`img.dilate(size,...)` 膨胀。`img.open(size,...)` 先腐蚀再膨胀以去孤点，`img.close(size,...)` 先膨胀再腐蚀以填小孔。
- `img.top_hat(size,...)` 取原图与开运算结果的绝对差突出亮细节，`img.black_hat(size,...)` 取闭运算结果与原图的绝对差突出暗细节。
- `img.lens_corr(strength=1.8,zoom=1,x_corr=0,y_corr=0)` 按径向反正切反查源像素，非负 strength 控制去鱼眼强度，0 关闭径向变形，偏移按像素计。需要按镜头标定强度。
- `img.rotation_corr(x_rotation=0,y_rotation=0,z_rotation=0,x_translation=0,y_translation=0,zoom=1,fov=60)` 依次按 X、Y、Z 轴旋转并透视投影，角度单位为度，正 Z 在图上顺时针。平移单位为像素，fov 为对角视场角。未实现 corners 四点映射。两种校正均用最近邻采样，zoom 至少 0.001，保留原尺寸，越界填黑。

## 图传、诊断与测速

Studio 的 FPS 统计窗口收到并处理的图像数。USB 可能成批交付图像，程序允许最多 8 帧在途，后续帧在队列满时会被跳过。Qt 可能合并绘制，屏幕实际刷新还取决于显示器。要测纯采集速度，请关闭图传。

- `sensor._stream(enable)` 是内部开关，返回 `None`。Studio 运行时自动打开，脚本结束时关闭。未调用 `show()` 的上一帧会在下一次 `snapshot()` 时自动发送。切换开关会清除待发帧。单次拍照要显式 `show()`。脱机运行时保持关闭。
- `sensor.__read_reg(address)` 按地址 0～65535 读取一个寄存器字节，返回 0～255。例如 `hex(sensor.__read_reg(0x300a))`。只用于诊断。
- 参数类型错误一般抛 `TypeError`，越界或非法组合抛 `ValueError`。JPEG 局部裁剪、手动增益和指定白平衡增益抛 `NotImplementedError`。采集超时、寄存器错误或 USB 发送失败可抛 `OSError`。连续保留大图可能抛 `MemoryError`。

在 Studio 中运行以下脚本测板端速度。用 `time.ticks_diff` 处理计时器回绕。图传开启时，`snapshot()` 和 `show()` 还可能等待 USB，电脑解码和绘制也要花时间。

```python
import sensor, time, gc
sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)
sensor._stream(False)
sensor.skip_frames(30)
gc.collect()
start = time.ticks_us()
for i in range(300):
    img = sensor.snapshot()
dt = time.ticks_diff(time.ticks_us(), start)
print("FPS", 300000000 / dt)
sensor.shutdown()
```

## 底层 camera 驱动

本节是随固件编译的 micropython-camera-API 0.8.0。直接使用它时先 `sensor.shutdown()`，不要让两个接口同时占用同一个摄像头。驱动枚举通过 `dir(camera.FrameSize)`、`dir(camera.PixelFormat)` 查看，枚举存在不保证硬件和 Studio 都支持。`camera.Version()` 可查询底层 esp32-camera 版本，本板返回 v2.2.0。

```python
import camera
cam = camera.Camera(frame_size=camera.FrameSize.QQVGA,
                    pixel_format=camera.PixelFormat.JPEG,
                    grab_mode=camera.GrabMode.LATEST, fb_count=2)
try:
    cam.vflip = True
    frame = cam.capture()
    if frame is not None:
        print(cam.sensor_name, cam.pixel_width, len(frame))
        cam.free_buffer()
finally:
    cam.deinit()
```

- `camera.Camera(...)` 的参数只用关键字。`frame_size`、`pixel_format`、`jpeg_quality` 选尺寸、格式和质量，底层默认 QQVGA、RGB565、85。`fb_count` 控制缓冲数量，本板默认 2。`grab_mode` 可用 `camera.GrabMode.LATEST` 优先新帧或 `WHEN_EMPTY` 有空缓冲才填充。`jpeg_buffer_size=0` 自动选 JPEG 缓冲字节数。`init=False` 延后初始化。
- 本板预设引脚和 `xclk_freq` 外部时钟。移植时才调整 `data_pins` 八根数据线、`pclk_pin` 像素时钟、`vsync_pin` 帧同步、`href_pin` 行有效、`xclk_pin` 时钟输出、`sda_pin` 和 `scl_pin` 控制总线或 `i2c` 对象，以及 `powerdown_pin`、`reset_pin` 电源与复位脚。
- `cam.init()` 启动，`cam.deinit()` 释放。可用 `with camera.Camera() as cam:` 管理。`cam.reconfigure(frame_size=..., pixel_format=..., grab_mode=..., fb_count=...)` 重新配置，省略项保留。`cam.frame_available()` 返回是否有帧。`cam.capture()` 返回借用的 `memoryview` 或超时返回 `None`。下次采集、`cam.free_buffer()`、重新配置或关闭后视图失效。需保留时先 `bytes(frame)`。

下表的每个属性 `name` 都能用 `cam.get_name()` 读取，可写项还能用 `cam.set_name(value)`。例如 `cam.set_brightness(1)` 与 `cam.brightness = 1`。这些底层控制受传感器驱动支持范围限制，部分读数来自驱动缓存。直接操作底层时不套用上面的高速时序和微秒换算。

| 属性 | 含义 |
| --- | --- |
| `sensor_name`、`max_frame_size`、`pixel_width`、`pixel_height` | 只读，型号、最大尺寸枚举、当前宽和高 |
| `pixel_format`、`fb_count`、`grab_mode` | 只读，格式、缓冲数和采集策略，改动用 `reconfigure` |
| `frame_size`、`quality`、`colorbar` | 尺寸、JPEG 质量、彩条 |
| `hmirror`、`vflip`、`dcw` | 水平镜像、垂直翻转、降采样开关 |
| `brightness`、`contrast`、`saturation`、`sharpness`、`denoise` | 亮度、对比度、饱和度、锐度、降噪级别 |
| `whitebal`、`awb_gain`、`wb_mode`、`special_effect` | 自动白平衡、白平衡增益开关、白平衡预设编号、特效编号 |
| `gain_ctrl`、`agc_gain`、`gainceiling` | 自动增益、驱动增益档位、增益上限枚举，例如 `camera.GainCeiling.X8` |
| `exposure_ctrl`、`aec2`、`aec_value`、`ae_level` | 自动曝光、辅助曝光控制、OV3660 曝光行数、自动曝光目标补偿 |
| `bpc`、`wpc`、`raw_gma`、`lenc` | 黑点校正、白点校正、原始伽马校正、镜头校正开关 |

`cam.supports_jpeg` 是只读布尔属性，用于判断是否支持 JPEG。

各档板端和 USB 实测见 [测试记录](测试记录.md)。
