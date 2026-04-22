# OpenSLR 开源语音数据集处理工具

从 **OpenSLR** 下载和处理**真实的开源语音数据集**。所有使用的数据集都是**确实存在**的，可以直接下载。

## ⚠️ 重要说明

**本工具使用确实存在的 OpenSLR 数据集**，不是模拟数据：
- ✅ **英语**: LibriSpeech (OpenSLR #12) - 确实存在
- ✅ **中文**: AISHELL-1 (OpenSLR #33) - 确实存在  
- ✅ **法语**: Multilingual LibriSpeech French (OpenSLR #94) - 确实存在

这些数据集都是**真实的人类语音**，不是正弦波或模拟数据。

## 功能特性

- ✅ **真实语音数据** - 从 OpenSLR 下载真实的开源语音数据集
- ✅ **多语言支持** - 英语、中文、法语
- ✅ **多格式转换** - wav、mp3、flac
- ✅ **时长筛选** - 5-30秒（可配置）
- ✅ **国内镜像加速** - 自动使用国内镜像
- ✅ **自动解压** - 支持 tar.gz 格式
- ✅ **生成标签文件** - lang_labels.csv

## 数据集信息

### 1. LibriSpeech (英语) - OpenSLR #12
- **来源**: LibriVox 有声读物
- **采样率**: 16kHz
- **格式**: FLAC
- **许可证**: CC BY 4.0
- **官网**: https://www.openslr.org/12/
- **下载大小**: dev-clean (337MB), test-clean (346MB)

### 2. AISHELL-1 (中文) - OpenSLR #33
- **来源**: 北京爱数智慧科技
- **采样率**: 16kHz
- **格式**: WAV
- **许可证**: CC BY-SA 4.0
- **官网**: https://www.openslr.org/33/
- **下载大小**: data_aishell (约15GB)

### 3. MLS French (法语) - OpenSLR #94
- **来源**: Multilingual LibriSpeech
- **采样率**: 16kHz
- **格式**: FLAC
- **许可证**: CC BY 4.0
- **官网**: https://openslr.org/94/
- **下载大小**: mls_french (约10GB+)

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 FFmpeg（用于 MP3 格式转换）

- **Windows**: 从 https://ffmpeg.org/download.html 下载，解压后将 `bin` 目录添加到系统 PATH
- **Linux**: `sudo apt install ffmpeg`
- **Mac**: `brew install ffmpeg`

### 3. 查看设置说明

```bash
python download_openslr.py --instruction
```

### 4. 下载数据集

由于数据集文件较大，建议**手动下载**后放到 `downloads/` 目录。

#### 下载链接

**官方地址：**
```bash
# 英语 - LibriSpeech (较小，推荐先测试)
wget https://www.openslr.org/resources/12/dev-clean.tar.gz -P downloads/en/
wget https://www.openslr.org/resources/12/test-clean.tar.gz -P downloads/en/

# 中文 - AISHELL-1 (较大，约15GB)
wget https://www.openslr.org/resources/33/data_aishell.tar.gz -P downloads/zh-CN/

# 法语 - MLS French (较大，约10GB+)
wget https://www.openslr.org/resources/94/mls_french.tar.gz -P downloads/fr/
```

**国内镜像（更快）：**
```bash
# 英语
wget http://openslr.magicdatatech.com/resources/12/dev-clean.tar.gz -P downloads/en/
wget http://openslr.magicdatatech.com/resources/12/test-clean.tar.gz -P downloads/en/

# 中文
wget http://openslr.magicdatatech.com/resources/33/data_aishell.tar.gz -P downloads/zh-CN/

# 法语
wget http://openslr.magicdatatech.com/resources/94/mls_french.tar.gz -P downloads/fr/
```

#### 目录结构

下载完成后，目录结构应该是：
```
downloads/
├── en/
│   ├── dev-clean.tar.gz
│   └── test-clean.tar.gz
├── zh-CN/
│   └── data_aishell.tar.gz
└── fr/
    └── mls_french.tar.gz
```

### 5. 处理数据

```bash
python download_openslr.py --process --labels
```

这会：
1. 自动解压下载的压缩包
2. 筛选时长 5-30 秒的音频
3. 转换为 wav、mp3、flac 三种格式
4. 生成 `lang_labels.csv` 标签文件
5. 生成统计信息

### 6. 验证结果

```bash
python verify_results.py
```

## 目录结构

```
audio/
├── config.yaml              # 配置文件
├── download_openslr.py      # 主下载脚本（推荐使用）
├── download_common_voice.py # 旧版 Hugging Face 脚本（备用）
├── process_common_voice.py  # 旧版处理脚本（备用）
├── verify_results.py        # 结果验证脚本
├── requirements.txt         # Python依赖
├── README.md               # 本文档
├── downloads/              # 下载的压缩包
│   ├── en/                # 英语数据集
│   │   └── *.tar.gz
│   ├── zh-CN/            # 中文数据集
│   │   └── *.tar.gz
│   └── fr/               # 法语音频集
│       └── *.tar.gz
├── raw_audio/            # 处理后的音频
│   ├── en/              # 英语音频
│   │   ├── en_xxx.wav
│   │   ├── en_xxx.mp3
│   │   └── en_xxx.flac
│   ├── zh-CN/          # 中文音频
│   └── fr/             # 法语音频
├── output/             # 输出目录
│   ├── lang_labels.csv # 语言标签文件
│   └── statistics.txt  # 统计信息
└── cache/             # 缓存目录
    └── ...            # 解压的临时文件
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
  - "wav"
  - "mp3"
  - "flac"

dataset:
  use_mirror: true      # 使用国内镜像
  mirror_url: "http://openslr.magicdatatech.com"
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

## 命令行参数

### download_openslr.py（推荐）

```bash
# 查看设置说明
python download_openslr.py --instruction

# 处理已下载的数据
python download_openslr.py --process

# 生成标签文件
python download_openslr.py --labels

# 完整流程
python download_openslr.py --process --labels

# 使用自定义配置
python download_openslr.py --config my_config.yaml
```

### verify_results.py

```bash
# 验证处理结果
python verify_results.py
```

## 技术要求

- **Python**: 3.7+
- **FFmpeg**: 用于 MP3 格式转换（可选）
- **磁盘空间**: 
  - 最小测试: 英语 dev-clean + test-clean ≈ 700MB
  - 完整数据集: 英语 + 中文 + 法语 ≈ 25GB+
- **内存**: 建议 8GB+

## 常见问题

### Q: 下载速度慢？

A: 已默认启用国内镜像 `http://openslr.magicdatatech.com`。如果仍然慢：
1. 使用下载工具（如 IDM、迅雷）手动下载
2. 在网络稳定时段下载
3. 先只下载英语的 `dev-clean.tar.gz` (337MB) 测试

### Q: 数据集太大，不想全部下载？

A: **建议先测试英语的小数据集**：
- `dev-clean.tar.gz` - 337MB
- `test-clean.tar.gz` - 346MB

这两个文件足够提取 350 个样本进行测试。

### Q: FFmpeg 安装后仍报错？

A: 确保 FFmpeg 已添加到系统 PATH：
- Windows: 将 ffmpeg.exe 所在目录添加到环境变量 PATH
- 重启终端使环境变量生效

### Q: 样本数不够怎么办？

A: 可以：
1. 下载更多子集（如 `train-clean-100.tar.gz` 6GB）
2. 增加 `config.yaml` 中每种语言的 `samples` 数量
3. 检查已下载的数据集是否完整

## 许可证

### 本工具代码

MIT License

### 使用的数据集

| 数据集 | 许可证 |
|--------|--------|
| LibriSpeech | CC BY 4.0 |
| AISHELL-1 | CC BY-SA 4.0 |
| MLS French | CC BY 4.0 |

使用数据集时请遵循相应的许可证条款。

## 引用

如果在学术研究中使用这些数据集，请引用相应的论文：

**LibriSpeech:**
```bibtex
@inproceedings{panayotov2015librispeech,
  title={Librispeech: an ASR corpus based on public domain audio books},
  author={Panayotov, Vassil and Chen, Guoguo and Povey, Daniel and Khudanpur, Sanjeev},
  booktitle={2015 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)},
  pages={5206--5210},
  year={2015},
  organization={IEEE}
}
```

**AISHELL-1:**
```bibtex
@inproceedings{bu2017aishell,
  title={Aishell-1: An open-source mandarin speech corpus and a speech recognition baseline},
  author={Bu, Hui and Du, Jiayu and Na, Xingyu and Wu, Binhui and Zheng, Hao and Huang, Zhiye},
  booktitle={2017 Asia-Pacific Signal and Information Processing Association Annual Summit and Conference (APSIPA ASC)},
  pages={1393--1399},
  year={2017},
  organization={IEEE}
}
```

**Multilingual LibriSpeech:**
```bibtex
@inproceedings{pratap2020mls,
  title={MLS: A large-scale multilingual dataset for speech research},
  author={Pratap, Vineel and Han, Changhan and Gao, Yuqi and Buli, Gabriel and Xu, Qiantong and Synnaeve, Gabriel and Collobert, Ronan},
  booktitle={Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)},
  pages={5289--5302},
  year={2020}
}
```
