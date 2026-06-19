# 开门识别联动服务

## 项目简报

这是一个运行在 Mac 上的 Python 3.11 命令行脚本服务。服务在指定时间段读取网络摄像机画面，识别人形，并在满足低亮度、连续有人等条件后执行本地开灯脚本。

当前版本满足条件时，控制台输出“确认可以发送开灯”，并执行 `./opendoor_service/light_on.py`。

## 需求描述

服务只在 `17:00 - 20:00` 生效。非生效时段不抓帧、不执行 YOLO 检测、不触发开灯动作。

生效时段内，服务主循环按 `IDLE_INTERVAL_SECONDS` 从 RTSP 摄像机抓取一帧画面，并使用 YOLO 检测画面中是否有人。

检测到有人后进入触发状态流程：

1. 判断当前时间是否在 `17:00 - 20:00`。
2. 若不在时间范围内，退出触发状态。
3. 判断当前画面亮度是否低于阈值。
4. 若画面亮度较高，控制台输出“高亮度,无需开灯”，退出触发状态。
5. 若画面亮度较低，开始高频确认。
6. 高频确认每秒检测一次，要求连续 3 次都检测到有人。
7. 若任意一次未检测到有人，退出触发状态。
8. 若连续 3 次都有人，控制台输出“确认可以发送开灯”，并执行本地开灯脚本。
9. 成功触发后进入 60 秒冷却期，避免短时间重复触发。

## 技术栈

- Python 3.11
- OpenCV：RTSP 抓帧、截图保存、亮度计算
- Ultralytics YOLO：人形识别
- 命令行脚本运行
- `.env` 环境变量配置

## 执行流程

安装依赖：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

创建配置文件：

```bash
cp .env.example .env
```

编辑 `.env`，至少确认 `RTSP_URL` 配置正确。

启动服务：

```bash
python main.py
```

也可以使用模块方式启动：

```bash
python -m opendoor_service.main
```

常用配置项：

```env
RTSP_URL=rtsp://admin:password@192.168.3.91:554/stream
DEBUG=false
MODEL_PATH=yolov8n.pt
PERSON_CONFIDENCE=0.5
YOLO_IMAGE_SIZE=640
DEBUG_SAVE_DETECTION_FRAMES=true
BRIGHTNESS_THRESHOLD=80
IDLE_INTERVAL_SECONDS=10
CONFIRM_INTERVAL_SECONDS=1
CONFIRM_REQUIRED_COUNT=3
COOLDOWN_SECONDS=60
SKIP_DETECTION_CYCLES_AFTER_ACTION=100
ACTIVE_START=17:00
ACTIVE_END=20:00
CAMERA_RECONNECT_EACH_READ=true
LIGHT_ON_SCRIPT_PATH=./opendoor_service/light_on.py
LIGHT_ON_TIMEOUT_SECONDS=120
```

debug 模式：

- `DEBUG=true` 时，关键事件截图保存到 `./pic`。
- `DEBUG=true` 时，日志文件保存到 `./log/opendoor.log`。
- `DEBUG=true` 时，控制台会输出每次人形检测的有人或无人结果，以及 YOLO 检测到的前几个类别和置信度。
- `DEBUG=true` 且 `DEBUG_SAVE_DETECTION_FRAMES=true` 时，每次检测都会保存原图和 YOLO 标注图到 `./pic`。
- `DEBUG=false` 时，默认只输出控制台日志。

如果画面中有人但一直输出无人，建议先查看 `./pic` 中的 `*_raw_*.jpg` 和 `*_annotated_*.jpg`，确认摄像头画面是否正确、人物是否太小或太暗。可以临时将 `PERSON_CONFIDENCE` 调低到 `0.25`，观察日志里的 `objects=` 是否开始出现 `person`。

RTSP 摄像头可能会在脚本睡眠期间积压旧帧。默认 `CAMERA_RECONNECT_EACH_READ=true` 会在每次检测前重新连接摄像头，以优先获取当前画面。如果后续确认摄像头不会返回旧帧，可以改为 `false` 以减少连接开销。

开灯脚本执行成功后，服务会按 `SKIP_DETECTION_CYCLES_AFTER_ACTION` 跳过后续主循环检测。默认值为 `100`，如果 `IDLE_INTERVAL_SECONDS=5`，则大约 500 秒不再检测，避免频繁重复触发。

## 数据表结构

当前版本不使用数据库。

## 错误处理

- RTSP 连接失败时记录错误，当前轮次跳过。
- 单次抓帧失败时尝试重连，超过重试次数后跳过当前轮次。
- YOLO 模型加载失败时，启动阶段会抛出明确错误。
- 人形识别异常时记录异常并退出当前轮次。
- 开灯脚本执行失败或超时时记录错误，服务继续运行。
- debug 目录不存在时自动创建。
- 用户按 `Ctrl+C` 时释放摄像头资源并退出服务。

