# voice_controller

[](https://docs.ros.org/en/humble/index.html)
[](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

基于 **sherpa-onnx** 离线语音方案 + **ReSpeaker XVF3800** 麦克风阵列 + **Ollama 本地大模型** 的 ROS 2 语音控制包。

说一句"小狗"即可唤醒，随后用中文指令控制机器人运动；还可以让它"说人话"，切换成大模型陪伴聊天模式，聊天时自动分析情绪并用狗叫回应。

## ✨ 功能特性

- 🔊 **离线关键词唤醒（KWS）**：sherpa-onnx Zipformer KWS，唤醒词「小狗 / 小爱同学」，全程离线运行
- 🗣️ **离线语音识别（STT）**：sherpa-onnx Zipformer CTC 中文模型（int8），支持自动断句、中文数字解析（如"左转三十度"）
- 🧭 **声源定位（DOA）**：读取 XVF3800 声源到达角度，喊"面向我"即可自动转向说话人
- 🐢 **运动控制**：将指令转成 `/turtle1/cmd_vel` 发布（可对接任意订阅 `Twist` 的底盘，自带 turtlesim 演示）
- 🧠 **本地大模型对话**：通过 Ollama API 调用本地模型，支持多轮上下文、情绪分析
- 🎵 **语音回复（TTS）**：Matcha 中英文 TTS 合成，狗模式下直接播放比熊犬叫声音效（开心/生气/难过/撒娇/警觉…）
- 🛠️ **全 YAML 配置**：设备、模型路径、灵敏度、唤醒词指令表均可在 `config.yaml` 中修改，无需改代码

## 📁 目录结构

```
voice_controller/
├── config.yaml                 # 全局配置文件（设备/模型/阈值/指令表）
├── package.xml                 # ROS 2 包描述文件
├── setup.py                    # ament_python 构建脚本
├── setup.cfg
├── launch/
│   └── turtle_cn.launch.py     # 一键启动：turtlesim + voice_node + llm_chat_node
├── voice_controller/           # Python 源码目录
│   ├── voice_node.py           # 【主节点】唤醒→识别→指令执行→TTS 回复
│   ├── llm_chat_node.py        # 【对话节点】Ollama 聊天 / 情绪分析
│   ├── config_loader.py        # 配置文件加载器（自动读取安装目录下的 config.yaml）
│   ├── stt.py                  # 语音识别封装：音频采集、断句、识别、中文数字解析
│   ├── kws.py                  # 关键词唤醒封装：唤醒判定与超时退出
│   ├── tts.py                  # 语音合成封装：TTS 播放与狗叫音效播放
│   └── Respeaker.py            # XVF3800 麦克风阵列 USB 驱动（读固件版本 / DOA）
├── model/                      # 音频资源（随仓库附带）；离线模型不在仓库内，需用脚本下载
│   ├── sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01/   # KWS 唤醒模型（脚本下载）
│   ├── sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03/            # STT 识别模型（脚本下载）
│   ├── TTS_Model/
│   │   ├── matcha-icefall-zh-en/          # Matcha 中英文 TTS 模型（脚本下载）
│   │   └── vocos-16khz-univ.onnx          # TTS 声码器（脚本下载）
│   └── BiXiong_Dog/            # 比熊犬叫声音效（兴奋/生气/难过/撒娇/警觉/友好，随仓库附带）
├── scripts/
│   └── download_models.sh      # 一键下载全部离线模型（约 600MB）
├── resource/
└── test/                       # colcon 自动化测试（flake8 / pep257 / copyright）
```

## 🔧 环境要求

| 项目     | 要求                                                                        |
| ------ | ------------------------------------------------------------------------- |
| 操作系统   | Ubuntu 22.04（推荐）/ 20.04                                                   |
| ROS 2  | Humble 或更高版本（`rclpy`、`std_msgs`、`geometry_msgs`、`turtlesim`、`launch_ros`） |
| Python | ≥ 3.10                                                                    |
| 硬件     | ReSpeaker XVF3800 USB 麦克风阵列（VID `0x2886` / PID `0x001A`）                  |
| 大模型    | [Ollama](https://ollama.com/) + 本地已下载的对话模型                                |

## 📦 安装

```bash
git clone https://github.com/wxuuelin/voice_controller.git ~/ros2_ws/src/voice_controller
```

### 1. 安装 ROS 2 与基础工具

```bash
# 以 Humble 为例，其他版本参考 ROS 官方文档
sudo apt install software-properties-common
sudo add-apt-repository universe
sudo apt update && sudo apt install curl -y
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt update && sudo apt install ros-humble-desktop ros-dev-tools -y
```

### 2. 安装所需 Python 功能包

```bash
pip3 install sherpa-onnx>=1.10     # 离线 KWS/STT/TTS 推理
pip3 install sounddevice           # 音频采集与播放（PortAudio 封装）
pip3 install soundfile             # 读取 wav 音效
pip3 install numpy                 # 音频数组处理
pip3 install pyusb                 # USB 设备读写（Respeaker.py 依赖）
pip3 install libusb-package        # 跨平台 libusb 驱动加载
pip3 install pyyaml                # 解析 config.yaml
pip3 install requests              # 调用 Ollama HTTP API
```

安装音频系统依赖（sounddevice 需要的底层库）：

```bash
sudo apt install libportaudio2 libusb-1.0-0 ffmpeg -y
```

### 3. 下载离线模型（必做）

> ⚠️ 由于模型体积较大（共约 600MB），本仓库**不包含**模型文件，只附带 `model/BiXiong_Dog/` 狗叫音效。首次使用前请先运行下载脚本（下载地址均为 sherpa-onnx 官方 Releases，脚本支持断点续传，已下载的部分会自动跳过）：

```bash
bash scripts/download_models.sh
```

脚本完成后，`model/` 目录结构如下（与 `config.yaml` 中的路径一致）：

| 用途      | 生成目录                                                          | 来源                                                                                                                                  |
| ------- | ------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| STT 识别  | `model/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03`（351MB）  | [sherpa-onnx asr-models Releases](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03.tar.bz2) |
| KWS 唤醒  | `model/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01`（36MB） | [sherpa-onnx kws-models Releases](https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/sherpa-onnx-kws-zipformer-wenetspeech-3.3M-2024-01-01.tar.bz2) |
| TTS 合成  | `model/TTS_Model/matcha-icefall-zh-en`（73MB）                 | [sherpa-onnx tts-models Releases](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/matcha-icefall-zh-en.tar.bz2) |
| TTS 声码器 | `model/TTS_Model/vocos-16khz-univ.onnx`（52MB）                 | [sherpa-onnx vocoder-models Releases](https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/vocos-16khz-univ.onnx) |

更多模型选择见 [sherpa-onnx 预训练模型文档](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/index.html)。

### 4. 安装并配置 Ollama（对话功能）

```bash
curl -fsSL https://ollama.com/install.sh | sh    # 安装 Ollama
ollama serve                                     # 启动服务（默认 127.0.0.1:11434）
ollama pull qwen3.5:2b                           # 下载 config.yaml 中配置的对话模型
```

### 5. 连接麦克风阵列并确认设备

将 ReSpeaker XVF3800 通过 USB 接入，查询其在系统中的录音设备编号：

```bash
python3 -c "import sounddevice as sd; print(sd.query_devices())"
```

找到 XVF3800 对应的输入设备 `index`（例如 `5`），填入 [config.yaml](config.yaml) 的 `XVF3800.device_index`。

## ⚙️ 配置说明

所有可调参数集中在 [config.yaml](config.yaml)，修改后重新 `colcon build` 即生效（构建时会把 config.yaml 拷贝到 install 目录，程序通过 `config_loader.py` 读取安装目录下的副本）：

> ⚠️ `config.yaml` 中各模型路径（`stt_model_dir`、`kws_model_dir`、`tts_model_dir`、`vocoder_path`、`sound_dir`）默认为**绝对路径**，clone 到自己机器后请改成你的实际目录（例如 `~/ros2_ws/src/voice_controller/model/...`）。

```yaml
XVF3800:
  device_index: 5        # 麦克风阵列的 sounddevice 设备编号
  sample_rate: 16000     # 采样率
  channels: 2            # 通道数

stt:                     # 语音识别
  silence_threshold: 0.01   # 静音判定阈值，环境噪声大时调高
  min_speech_sec: 0.8       # 最短有效语句时长
  max_speech_sec: 4.0       # 超长自动截断
  silence_sec: 0.8          # 静音多久判定说完

kws:                     # 关键词唤醒
  wake_timeout_sec: 30.0    # 唤醒后保持多久无指令自动休眠
  kws_threshold: 0.15       # 灵敏度，越低越容易唤醒（误唤醒也越多）

tts:                     # 语音合成与音效
  tts_model_dir: ...        # TTS 模型目录
  vocoder_path: ...         # 声码器路径
  sound_dir: ...            # 狗叫音效目录

llm:                     # 大模型
  ollama_url: "http://127.0.0.1:11434/api/chat"
  model: "qwen3.5:2b"       # 需提前 ollama pull
  system_prompt: ...        # 聊天模式人设
  emotion_prompt: ...       # 狗模式情绪分类提示词
  num_predict: 60           # 回复最大 token 数

commands:                # 指令关键词表，可自由增删
  前进: ["前进", "向前", "往前走", "走", "往前", "钱进"]
  后退: ["后退", "向后", "往后", "退后"]
  停止: ["停止", "停下", "停"]
  左转: ["左转", "向左转"]
  右转: ["右转", "向右转"]
  面向我: ["面向我", "朝向我", "看着我"]
  说人话: ["说人话", "说话"]
  变小狗: ["变小狗", "变为小狗", "变回小狗"]
```

## 🚀 构建与运行

```bash
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y   # 安装 ROS 依赖
colcon build --packages-select voice_controller
source install/setup.bash

# 确认 Ollama 已在运行
ollama serve   # 已运行则跳过

# 一键启动：turtlesim + voice_node + llm_chat_node
ros2 launch voice_controller turtle_cn.launch.py
```

看到 `VoiceNode 已启动...` 和 `LLM 对话节点已启动` 后即可开始语音交互。也可以单独运行各节点：

```bash
ros2 run voice_controller voice_node
ros2 run voice_controller llm_chat_node
```

> 💡 只想测试语音链路、不需要海龟界面时，可以不启动 turtlesim：指令照常发布到 `/turtle1/cmd_vel`，只是没有可视化窗口。

## 🗣️ 使用方法

1. **唤醒**：对麦克风说「**小狗**」或「**小爱同学**」，机器人发出一声狗叫表示已唤醒；
2. **下达指令**：唤醒后 30 秒内说出指令（见下表），每执行一条指令唤醒计时自动刷新；
3. **切换聊天**：说「**说人话**」，机器人回答"好的，我在"并进入大模型聊天模式，随便聊；
4. **切回宠物**：聊天中说「**变小狗**」，回到狗模式——之后说话它只判断情绪并用对应叫声回应。

### 指令表

| 语音指令        | 行为                            | 示例             |
| ----------- | ----------------------------- | -------------- |
| 小狗 / 小爱同学   | 唤醒                            | "小狗"           |
| 前进 / 向前 / 走 | 以 `linear.x = 1.0` 前进         | "往前走"          |
| 后退 / 向后     | 以 `linear.x = -1.0` 后退        | "后退"           |
| 停止 / 停      | 发布零速 Twist                    | "停下"           |
| 左转 / 右转     | 原地转指定角度，**默认 90°**，支持中文/阿拉伯数字 | "左转三十度"、"右转45" |
| 面向我         | 读取 XVF3800 DOA，转向说话人方向        | "面向我"          |
| 说人话         | 切换到 LLM 聊天模式                  | "说人话"          |
| 变小狗         | 切回狗模式                         | "变回小狗"         |
| 其他任意语句      | 转发给 LLM 节点处理                  | "小狗狗今天开心吗"     |

### ROS 话题接口

| 话题                 | 类型                    | 方向    | 说明                                      |
| ------------------ | --------------------- | ----- | --------------------------------------- |
| `/turtle1/cmd_vel` | `geometry_msgs/Twist` | 发布    | 运动控制指令                                  |
| `/speech_text`     | `std_msgs/String`     | 发布    | 识别出的文本 → LLM 节点                         |
| `/llm_response`    | `std_msgs/String`     | 发布/订阅 | LLM 回复 → TTS 播放                         |
| `/is_dog`          | `std_msgs/Bool`       | 发布    | 狗模式/人模式状态（latched，QoS: TRANSIENT_LOCAL） |
| `/turtle1/pose`    | `turtlesim/Pose`      | 订阅    | 海龟朝向，用于闭环转向控制                           |

不想用小海龟、想接自己的底盘？只需让底盘节点订阅 `/turtle1/cmd_vel`，转向闭环部分参考 `voice_node.py` 中的 `on_pose()` 替换为自己的里程计/IMU 反馈即可。

## ✅ 测试

### 1. 自动化测试（lint 检查）

```bash
cd ~/ros2_ws
colcon build --packages-select voice_controller
colcon test --packages-select voice_controller
colcon test-result --all --verbose        # 查看详细结果
```

### 2. 话题级功能验证

```bash
# 终端 A：启动系统
ros2 launch voice_controller turtle_cn.launch.py

# 终端 B：观察运动指令
ros2 topic echo /turtle1/cmd_vel

# 终端 C：手动模拟识别文本（绕过麦克风，直接测试指令解析与 LLM）
ros2 topic pub --once /speech_text std_msgs/msg/String "{data: 前进}"
ros2 topic pub --once /speech_text std_msgs/msg/String "{data: 你今天开心吗}"
```

### 3. 模块级快速自检

```bash
# 确认麦克风阵列能读到 DOA
python3 -c "from voice_controller.Respeaker import ReSpeaker; print(ReSpeaker().get_doa())"

# 确认 TTS 正常出声（需已 source install/setup.bash）
python3 -c "from voice_controller.tts import Tts; Tts().speak('测试成功')"

# 确认 Ollama 接口连通
curl http://127.0.0.1:11434/api/chat -d '{"model":"qwen3.5:2b","messages":[{"role":"user","content":"hi"}],"stream":false}'
```

## ❓ 常见问题

| 问题                       | 解决方法                                                                                           |
| ------------------------ | ---------------------------------------------------------------------------------------------- |
| 找不到麦克风 `No device found` | 检查 USB 线与供电；Linux 下确认 `lsusb` 能看到 `2886:001a`                                                  |
| 识别一直没反应                  | 用 `python3 -c "import sounddevice; print(sounddevice.query_devices())"` 核对 `device_index` 是否填对 |
| 误唤醒频繁 / 唤醒不灵敏            | 调整 `kws.kws_threshold`（调高更难唤醒，调低更灵敏）                                                           |
| 环境嘈杂时乱识别                 | 调高 `stt.silence_threshold`；必要时缩短 `max_speech_sec`                                              |
| `无法连接 Ollama`            | 确认 `ollama serve` 已运行、`ollama pull` 已下载 config.yaml 中配置的模型                                     |
| USB 权限不足                 | 将用户加入相关权限组或添加 udev 规则：`sudo usermod -aG plugdev $USER` 后重新插拔设备                                 |
| 修改 config.yaml 不生效       | 重新执行 `colcon build`，程序读取的是 install 目录下的副本                                                      |

## 🗺️ TODO

- [ ] 将 turtlesim 转向闭环替换为真实底盘（`/odom` 或 IMU）
- [ ] 支持 RGB 灯效随情绪变化
- [ ] 唤醒词自定义训练（sherpa-onnx KWS 支持训练自定义关键词）

## 📄 License

MIT License
