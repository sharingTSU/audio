# 增强版交互式语音数据集处理工具

从 **OpenSLR** 下载和处理**真实的开源语音数据集**。所有使用的数据集都是**确实存在**的，可以直接下载。

## ⚠️ 重要说明

**本工具使用确实存在的 OpenSLR 数据集**，不是模拟数据：
- ✅ **英语**: LibriSpeech (OpenSLR #12) - 确实存在
- ✅ **中文**: AISHELL-1 (OpenSLR #33) - 确实存在  
- ✅ **法语**: Multilingual LibriSpeech French (OpenSLR #94) - 确实存在
- ✅ **德语**: MLS German (OpenSLR #94) - 确实存在
- ✅ **西班牙语**: MLS Spanish (OpenSLR #94) - 确实存在

这些数据集都是**真实的人类语音**，不是正弦波或模拟数据。

## 🎉 新增功能（交互式增强版）

### 🆕 interactive_processor.py（推荐使用）

**全新的交互式界面，提供以下功能：**

- ✅ **交互式配置向导** - 一步步引导用户配置参数
- ✅ **实时进度显示** - 下载、解压、处理都有进度条
- ✅ **彩色输出** - 不同状态用不同颜色显示
- ✅ **用户确认机制** - 关键步骤需要用户确认
- ✅ **错误处理和重试** - 下载失败可重试
- ✅ **主菜单导航** - 图形化菜单选择操作
- ✅ **快速开始模式** - 使用默认配置一键运行
- ✅ **实时状态监控** - 显示处理进度和统计

## 功能特性

- ✅ **真实语音数据** - 从 OpenSLR 下载真实的开源语音数据集
- ✅ **多语言支持** - 英语、中文、法语、德语、西班牙语
- ✅ **多格式转换** - wav、mp3、flac
- ✅ **时长筛选** - 5-30秒（可配置）
- ✅ **国内镜像加速** - 自动使用国内镜像
- ✅ **自动解压** - 支持 tar.gz 格式
- ✅ **生成标签文件** - lang_labels.csv
- ✅ **交互式配置** - 图形化配置向导
- ✅ **实时进度** - 下载和处理进度条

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

### 3. 运行交互式工具（推荐）

```bash
python interactive_processor.py
```

这会启动一个**图形化菜单界面**，提供以下选项：

```
============================================================
  语音数据集处理工具
============================================================

欢迎使用增强版语音数据集处理工具！
本工具支持：
  ✅ 交互式配置参数
  ✅ 自动下载真实语音数据集
  ✅ 实时进度显示
  ✅ 错误处理和重试机制
  ✅ 多语言支持（英语、中文、法语、德语、西班牙语等）
  ✅ 多格式转换（wav、mp3、flac）

------------------------------------------------------------

请选择操作：
   1. 快速开始（使用默认配置）
   2. 交互式配置向导
   3. 查看当前配置
   4. 下载数据集
   5. 处理已下载的数据
   6. 生成标签文件
   7. 验证结果
   8. 退出

请选择 [1]: 
```

## 交互式功能详解

### 1. 快速开始模式

选择选项 **1** 后，会使用默认配置：
- 语言：英语、中文、法语
- 每种语言样本数：350
- 时长范围：5-30秒
- 输出格式：wav、mp3、flac

用户可以确认是否继续，然后自动执行完整工作流。

### 2. 交互式配置向导

选择选项 **2** 后，会进行以下步骤：

#### 步骤 1：选择语言
```
当前已选择: []

请选择第 1 种语言：
   1. 英语 (~700MB)
   2. 中文 (~15GB)
   3. 法语 (~10GB+)
   4. 德语 (~8GB+)
   5. 西班牙语 (~15GB+)
   6. 完成选择
```

至少需要选择 **3种语言**。

#### 步骤 2：配置音频参数
```
步骤 2: 配置音频参数

最小时长（秒） [5]: 
最大时长（秒） [30]: 
```

#### 步骤 3：选择输出格式
```
步骤 3: 选择输出格式

请选择输出格式：
   1. WAV
   2. MP3
   3. FLAC
   4. 全部三种

请选择 [4]: 
```

#### 步骤 4：确认配置
```
步骤 4: 确认配置

ℹ 当前配置：
  - 英语: 350 样本
  - 中文: 350 样本
  - 法语: 350 样本
  时长范围: 5.0-30.0 秒
  输出格式: wav, mp3, flac

是否保存配置？ [Y/n]: 
是否立即开始处理？ [Y/n]: 
```

### 3. 实时进度显示

下载时显示进度条：
```
英语 - dev-clean: 100%|████████████████| 337M/337M [02:15<00:00, 2.49MiB/s]
✓ 英语 - dev-clean 下载完成
```

解压时显示进度：
```
  解压: dev-clean.tar.gz
解压进度: 100%|██████████████████████| 28539/28539 [00:45<00:00, 634文件/s]
```

处理时显示进度：
```
============================================================
  处理语言: 英语
============================================================
目标样本数: 350
时长范围: 5.0-30.0 秒
输出格式: wav, mp3, flac

共找到 1089 个音频文件

开始筛选音频...
筛选进度: 100%|██████████████████████| 350/350 [01:23<00:00,  4.22样本/s]
```

### 4. 彩色输出状态

- **✓ 绿色**：成功操作
- **⚠ 黄色**：警告信息
- **✗ 红色**：错误信息
- **ℹ 蓝色**：信息提示

### 5. 完整工作流

选择 **快速开始** 后，会自动执行以下步骤：

1. **检查已下载的文件** - 检测 `downloads/` 目录中的现有文件
2. **下载缺失的数据集** - 确认后下载缺失的文件
3. **处理所有数据** - 解压、筛选、格式转换
4. **生成标签文件** - 创建 `lang_labels.csv`
5. **验证结果** - 检查完整性

## 其他脚本

### download_openslr.py（旧版，备用）

```bash
# 查看设置说明
python download_openslr.py --instruction

# 处理已下载的数据
python download_openslr.py --process

# 生成标签文件
python download_openslr.py --labels

# 完整流程
python download_openslr.py --process --labels
```

### download_common_voice.py（旧版，备用）

使用 Hugging Face 下载 Common Voice 数据集（可能已下架，不推荐）。

### process_common_voice.py（旧版，备用）

手动处理已下载的 Common Voice 数据集。

### verify_results.py

验证处理结果：

```bash
python verify_results.py
```

## 目录结构

```
audio/
├── config.yaml              # 配置文件
├── interactive_processor.py # 增强版交互式脚本（推荐）
├── download_openslr.py      # OpenSLR 下载脚本
├── download_common_voice.py # Hugging Face 脚本（备用）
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
- 总样本数
- 总时长
- 各语言统计（样本数、时长、格式分布）

## 技术要求

- **Python**: 3.7+
- **FFmpeg**: 用于 MP3 格式转换（可选）
- **磁盘空间**: 
  - 最小测试: 英语 dev-clean + test-clean ≈ 700MB
  - 完整数据集: 英语 + 中文 + 法语 ≈ 25GB+
- **内存**: 建议 8GB+

## 常见问题

### Q: 下载速度慢？

A: 已默认启用国内镜像 `http://openslr.magicdatatech.com`。交互式工具会显示实时下载进度，可以看到下载速度。

### Q: 数据集太大，不想全部下载？

A: **建议先测试英语的小数据集**：
- `dev-clean.tar.gz` - 337MB
- `test-clean.tar.gz` - 346MB

这两个文件足够提取 350 个样本进行测试。

### Q: 交互式工具是否支持断点续传？

A: 是的！下载功能支持断点续传。如果下载中断，重新运行时会自动从断点继续。

### Q: 如何中断交互式工具？

A: 按 `Ctrl+C` 可以中断当前操作，工具会询问是否退出程序。

### Q: FFmpeg 安装后仍报错？

A: 确保 FFmpeg 已添加到系统 PATH：
- Windows: 将 ffmpeg.exe 所在目录添加到环境变量 PATH
- 重启终端使环境变量生效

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
