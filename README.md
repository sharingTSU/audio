# Common Voice 数据集处理工具

从开源语音数据集 Common Voice 获取并处理真实语音文件的完整工具集。

## ⚠️ 重要说明

**本工具使用 Hugging Face Datasets 下载真实的 Common Voice 语音数据**，不是模拟数据。数据包含：
- ✅ 真实人类语音（英语、中文、法语等）
- ✅ 正常的语音内容（不是正弦波噪声）
- ✅ 符合 Common Voice 官方许可协议

## 功能特性

- ✅ **真实语音数据** - 从 Hugging Face 下载真实的 Common Voice 数据集
- ✅ 支持多种语言（默认：英语、中文、法语）
- ✅ 支持多种音频格式（mp3、wav、flac）
- ✅ 音频时长筛选（5-30秒）
- ✅ 自动格式转换（使用 FFmpeg）
- ✅ 生成语言标签文件
- ✅ 国内镜像加速下载
- ✅ 完整的统计信息

## 快速开始

### 0. 前置准备

#### 创建 Hugging Face 账号（免费）

1. 访问 https://huggingface.co/join 注册账号
2. 验证邮箱

#### 同意 Common Voice 使用条款

1. 访问 https://huggingface.co/datasets/mozilla-foundation/common_voice_16_0
2. 点击 **Access repository** 按钮
3. 接受使用条款

#### 获取 Hugging Face Token

1. 访问 https://huggingface.co/settings/tokens
2. 点击 **Create new token**
3. 选择 **read** 权限
4. 复制生成的 token

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 FFmpeg（用于 MP3 格式）

- **Windows**: 从 https://ffmpeg.org/download.html 下载，解压后将 `bin` 目录添加到系统 PATH
- **Linux**: `sudo apt install ffmpeg`
- **Mac**: `brew install ffmpeg`

### 3. 登录 Hugging Face

#### 方法一：使用环境变量（推荐）

Windows PowerShell:
```powershell
$env:HF_TOKEN = "你的token"
```

Windows CMD:
```cmd
set HF_TOKEN=你的token
```

Linux/Mac:
```bash
export HF_TOKEN="你的token"
```

#### 方法二：使用 huggingface-cli 登录

```bash
huggingface-cli login
# 输入你的 token
```

### 4. 查看设置说明

```bash
python download_common_voice.py --instruction
```

### 5. 检查登录状态

```bash
python download_common_voice.py --check
```

### 6. 下载数据集

```bash
python download_common_voice.py --download
```

这会：
1. 下载英语、中文、法语各约 350 个样本
2. 自动筛选时长 5-30 秒的音频
3. 自动转换为 mp3、wav、flac 三种格式
4. 生成标签文件和统计信息

### 7. 验证结果

```bash
python verify_results.py
```

## 目录结构

```
audio/
├── config.yaml              # 配置文件
├── download_common_voice.py   # 主下载脚本（推荐使用）
├── process_common_voice.py    # 旧版处理脚本（备用）
├── verify_results.py         # 结果验证脚本
├── requirements.txt          # Python依赖
├── README.md                # 本文档
├── raw_audio/               # 处理后的音频目录
│   ├── en/                 # 英语音频
│   │   ├── en_xxx.mp3
│   │   ├── en_xxx.wav
│   │   └── en_xxx.flac
│   ├── zh-CN/             # 中文音频
│   └── fr/                # 法语音频
├── output/                 # 输出目录
│   ├── lang_labels.csv    # 语言标签文件
│   └── statistics.txt     # 统计信息
├── downloads/             # 下载的临时文件
└── hf_cache/             # Hugging Face 缓存
```

## 配置说明

编辑 `config.yaml` 自定义参数：

```yaml
languages:
  - code: "en"
    name: "英语"
    samples: 350      # 每种语言的样本数
  - code: "zh-CN"
    name: "中文"
    samples: 350
  - code: "fr"
    name: "法语"
    samples: 350

audio:
  min_duration: 5    # 最小时长（秒）
  max_duration: 30   # 最大时长（秒）
  total_samples: 1050  # 总样本数目标

formats:
  - "mp3"
  - "wav"
  - "flac"

huggingface:
  use_mirror: true      # 使用国内镜像加速
  mirror_url: "https://hf-mirror.com"
  use_streaming: true   # 流式下载（无需先下载整个数据集）
```

## 输出文件说明

### lang_labels.csv

语言标签文件，格式：

```csv
audio_id,lang
en_abc123def,en
zh-CN_xyz789abc,zh-CN
fr_def456ghi,fr
```

- `audio_id`: 音频文件名（不含扩展名）
- `lang`: 语言代码

### statistics.txt

处理统计信息，包含：
- 数据源信息
- 总样本数
- 总时长
- 各语言统计（样本数、时长、格式分布）
- 配置信息

## 命令行参数

### download_common_voice.py（推荐）

```bash
# 查看设置说明
python download_common_voice.py --instruction

# 检查登录状态
python download_common_voice.py --check

# 下载数据集
python download_common_voice.py --download

# 仅生成标签（需要已下载数据）
python download_common_voice.py --labels

# 使用自定义配置
python download_common_voice.py --config my_config.yaml
```

### verify_results.py

```bash
# 验证处理结果
python verify_results.py
```

## 技术要求

- **Python**: 3.8+
- **FFmpeg**: 用于 MP3 格式转换
- **Hugging Face 账号**: 免费注册
- **磁盘空间**: 建议至少 10GB（实际取决于样本数）
- **内存**: 建议 8GB+

## 常见问题

### Q: 下载速度慢？

A: 已默认启用国内镜像 `https://hf-mirror.com`。如果仍然慢，可以：
1. 检查网络连接
2. 在网络稳定时段下载
3. 减少 `samples` 数量先测试

### Q: 提示 "gated repository" 或访问被拒绝？

A: 请确保：
1. 已注册 Hugging Face 账号
2. 已访问 https://huggingface.co/datasets/mozilla-foundation/common_voice_16_0 
3. 已点击 **Access repository** 并接受条款
4. 已设置 `HF_TOKEN` 环境变量或使用 `huggingface-cli login`

### Q: FFmpeg 安装后仍报错？

A: 确保 FFmpeg 已添加到系统 PATH：
- Windows: 将 ffmpeg.exe 所在目录添加到环境变量 PATH
- 重启终端使环境变量生效

### Q: 下载中断后如何继续？

A: 直接重新运行脚本：
```bash
python download_common_voice.py --download
```

已下载的文件会被保留，新文件会追加下载。

### Q: 样本数不够怎么办？

A: 可以：
1. 增加 `config.yaml` 中每种语言的 `samples` 数量
2. 添加更多语言
3. 检查 Common Voice 对应语言的数据量是否足够

## Common Voice 数据集说明

Common Voice 是 Mozilla 主导的开源语音数据集项目：
- **官网**: https://commonvoice.mozilla.org
- **支持语言**: 286+ 种
- **总时长**: 超过 35,000 小时
- **许可证**: Mozilla Public License 2.0

### 数据集版本

本工具默认使用 `common_voice_16_0`，可以在 `config.yaml` 中修改：
```yaml
dataset:
  version: "mozilla-foundation/common_voice_16_0"
```

其他可用版本：
- `mozilla-foundation/common_voice_13_0`
- `mozilla-foundation/common_voice_11_0`
- 等等

## 许可证

### 本工具代码

MIT License

### Common Voice 数据集

Mozilla Public License 2.0

使用数据集时请遵循：
- 引用相关论文（如用于学术研究）
- 遵守数据使用条款
- 不用于非法目的

## 引用

如果在学术研究中使用 Common Voice 数据集，请引用：

```bibtex
@inproceedings{commonvoice:2020,
  author = {Ardila, R. and Branson, M. and Davis, K. and Henretty, M. and Kohler, M. and Meyer, J. and Morais, R. and Saunders, L. and Tyers, F. M. and Weber, G.},
  title = {Common Voice: A Massively-Multilingual Speech Corpus},
  booktitle = {Proceedings of the 12th Conference on Language Resources and Evaluation (LREC 2020)},
  pages = {4211--4215},
  year = 2020
}
```
