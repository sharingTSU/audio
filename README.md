# Common Voice 数据集处理工具

从开源语音数据集 Common Voice 获取并处理语音文件的完整工具集。

## 功能特性

- ✅ 支持多种语言（默认：英语、中文、法语）
- ✅ 支持多种音频格式（mp3、wav、flac）
- ✅ 音频时长筛选（5-30秒）
- ✅ 自动格式转换（使用 FFmpeg）
- ✅ 生成语言标签文件
- ✅ 完整的统计信息

## 目录结构

```
audio/
├── config.yaml              # 配置文件
├── process_common_voice.py   # 主处理脚本
├── generate_mock_data.py   # 模拟数据生成脚本（测试用）
├── verify_results.py      # 结果验证脚本
├── requirements.txt      # Python依赖
├── downloads/            # 下载的压缩包存放目录
├── raw_audio/          # 处理后的原始音频目录
│   ├── en/            # 英语音频
│   ├── zh-CN/         # 中文音频
│   └── fr/            # 法语音频
└── output/           # 输出目录
    ├── lang_labels.csv  # 语言标签文件
    └── statistics.txt   # 统计信息
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 FFmpeg

格式转换需要 FFmpeg：
- Windows: 从 https://ffmpeg.org/download.html 下载并添加到 PATH
- Linux: `sudo apt install ffmpeg`
- Mac: `brew install ffmpeg`

### 3. 方式一：使用真实 Common Voice 数据

#### 步骤 1: 查看下载说明

```bash
python process_common_voice.py --instruction
```

#### 步骤 2: 手动下载数据集

访问 https://commonvoice.mozilla.org/datasets，下载以下语言的数据集：
- 英语 (en)
- 中文 (zh-CN)
- 法语 (fr)

将下载的 `.tar.gz` 文件放到 `downloads/` 目录。

#### 步骤 3: 解压数据

```bash
python process_common_voice.py --extract
```

#### 步骤 4: 处理数据

```bash
python process_common_voice.py --process
```

### 4. 方式二：使用模拟数据（快速测试）

```bash
python generate_mock_data.py
```

这会生成符合要求的模拟音频数据，用于测试整个流程。

### 5. 验证结果

```bash
python verify_results.py
```

## 配置说明

编辑 `config.yaml` 可以自定义参数：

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
  total_samples: 1050  # 总样本数
  total_hours: 1.5      # 总时长要求

formats:
  - "mp3"
  - "wav"
  - "flac"
```

## 输出文件说明

### lang_labels.csv

语言标签文件，格式：

```csv
audio_id,lang
en_000000_1234,en
zh-CN_000000_5678,zh-CN
fr_000000_9012,fr
```

- `audio_id`: 音频文件名（不含扩展名）
- `lang`: 语言代码

### statistics.txt

处理统计信息，包含：
- 总样本数
- 总时长
- 各语言统计
- 各格式分布

## 命令行参数

### process_common_voice.py

```bash
# 查看下载说明
python process_common_voice.py --instruction

# 检查下载状态
python process_common_voice.py --check

# 解压数据
python process_common_voice.py --extract

# 处理数据
python process_common_voice.py --process

# 完整流程
python process_common_voice.py --extract --process

# 使用自定义配置
python process_common_voice.py --config my_config.yaml
```

### generate_mock_data.py

```bash
# 生成模拟数据
python generate_mock_data.py

# 使用自定义配置
python generate_mock_data.py --config my_config.yaml
```

### verify_results.py

```bash
# 验证处理结果
python verify_results.py
```

## 技术要求

- Python 3.7+
- FFmpeg（用于格式转换）
- 磁盘空间：根据数据集大小而定（建议至少 10GB）

## Common Voice 数据集说明

Common Voice 是 Mozilla 主导的开源语音数据集项目：
- 官网：https://commonvoice.mozilla.org
- 支持 286+ 种语言
- 总时长超过 35,000 小时
- 采用 MPL 2.0 开源协议

### 数据集结构

下载的数据集压缩包包含：
```
[lang.tar.gz/
├── clips/              # 音频文件（MP3格式）
├── validated.tsv       # 已验证数据
├── train.tsv          # 训练集
├── test.tsv           # 测试集
├── dev.tsv            # 开发集
└── ...
```

## 常见问题

### Q: 下载速度慢怎么办？

A: Common Voice 数据集较大，建议：
1. 使用下载工具支持断点续传
2. 选择较新版本的数据集（通常更稳定）
3. 考虑使用模拟数据先测试流程

### Q: FFmpeg 安装后仍报错？

A: 确保 FFmpeg 已添加到系统 PATH：
- Windows: 将 ffmpeg.exe 所在目录添加到环境变量 PATH
- 或在 `config.yaml` 中可以自定义 FFmpeg 路径（如需）

### Q: 样本数不够怎么办？

A: 可以：
1. 增加 `config.yaml` 中每种语言的 `samples` 数量
2. 添加更多语言
3. 检查 `validated.tsv` 中的数据量是否足够

## 标签文件示例

处理完成后，`raw_audio/` 目录结构：
```
raw_audio/
├── en/
│   ├── en_000000_1234.mp3
│   ├── en_000001_5678.wav
│   └── ...
├── zh-CN/
│   ├── zh-CN_000000_9012.flac
│   └── ...
└── fr/
    └── ...
```

`lang_labels.csv` 示例：
```csv
audio_id,lang
en_000000_1234,en
en_000001_5678,en
zh-CN_000000_9012,zh-CN
fr_000000_3456,fr
```

## 许可证

本工具采用 MIT 许可证。
Common Voice 数据集采用 Mozilla Public License 2.0。
