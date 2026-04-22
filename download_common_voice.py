#!/usr/bin/env python3
"""
Common Voice 数据集处理脚本 - 使用 Hugging Face Datasets
从 Hugging Face 下载真实的 Common Voice 语音数据
"""

import os
import sys
import csv
import subprocess
import shutil
import argparse
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import yaml
import numpy as np
import soundfile as sf

try:
    from datasets import load_dataset, IterableDataset
    DATASETS_AVAILABLE = True
except ImportError:
    DATASETS_AVAILABLE = False
    print("警告: datasets 库未安装。请运行: pip install datasets")


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.dataset_version = self.config['dataset']['version']
        self.use_huggingface = self.config['dataset']['use_huggingface']
        
        self.hf_use_mirror = self.config['huggingface'].get('use_mirror', True)
        self.hf_mirror_url = self.config['huggingface'].get('mirror_url', "https://hf-mirror.com")
        self.hf_use_streaming = self.config['huggingface'].get('use_streaming', True)
        
        self.languages = self.config['languages']
        self.min_duration = self.config['audio']['min_duration']
        self.max_duration = self.config['audio']['max_duration']
        self.total_samples = self.config['audio']['total_samples']
        self.total_hours = self.config['audio']['total_hours']
        self.sample_rate = self.config['audio']['sample_rate']
        self.formats = self.config['formats']
        
        self.raw_audio_dir = Path(self.config['paths']['raw_audio_dir'])
        self.download_dir = Path(self.config['paths']['download_dir'])
        self.output_dir = Path(self.config['paths']['output_dir'])
        self.cache_dir = Path(self.config['paths'].get('cache_dir', './hf_cache'))
        
        self.ffmpeg_enabled = self.config['ffmpeg']['enabled']
        self.ffmpeg_codecs = {
            'mp3': self.config['ffmpeg']['codec_mp3'],
            'wav': self.config['ffmpeg']['codec_wav'],
            'flac': self.config['ffmpeg']['codec_flac']
        }


class CommonVoiceDownloader:
    def __init__(self, config: Config):
        self.config = config
        self._setup_huggingface()
        self._ensure_directories()
    
    def _setup_huggingface(self):
        if self.config.hf_use_mirror:
            os.environ["HF_ENDPOINT"] = self.config.hf_mirror_url
            print(f"已配置 Hugging Face 镜像: {self.config.hf_mirror_url}")
    
    def _ensure_directories(self):
        self.config.raw_audio_dir.mkdir(parents=True, exist_ok=True)
        self.config.download_dir.mkdir(parents=True, exist_ok=True)
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        self.config.cache_dir.mkdir(parents=True, exist_ok=True)
        
        for lang in self.config.languages:
            lang_dir = self.config.raw_audio_dir / lang['code']
            lang_dir.mkdir(parents=True, exist_ok=True)
    
    def _check_ffmpeg(self) -> bool:
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                    capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def print_setup_instructions(self):
        print("=" * 70)
        print("Common Voice 数据集下载设置")
        print("=" * 70)
        print("\n📦 数据源: Hugging Face Datasets")
        print(f"   数据集: {self.config.dataset_version}")
        print(f"   镜像加速: {'已启用 (' + self.config.hf_mirror_url + ')' if self.config.hf_use_mirror else '未启用'}")
        
        print("\n🌍 目标语言:")
        for lang in self.config.languages:
            print(f"   - {lang['name']} ({lang['code']}): {lang['samples']} 样本")
        
        print("\n🎵 音频参数:")
        print(f"   时长范围: {self.config.min_duration}-{self.config.max_duration} 秒")
        print(f"   目标格式: {', '.join(self.config.formats)}")
        print(f"   总样本数: ≥ {self.config.total_samples}")
        
        print("\n⚠️  前置要求:")
        print("1. Hugging Face 账号 (免费注册: https://huggingface.co/join)")
        print("2. 同意 Common Voice 使用条款:")
        print(f"   访问 https://huggingface.co/datasets/{self.config.dataset_version}")
        print("   点击 'Access repository' 并接受条款")
        print("3. 获取 Hugging Face Token:")
        print("   访问 https://huggingface.co/settings/tokens")
        print("   创建一个 'read' 权限的 token")
        
        print("\n📝 使用步骤:")
        print("方法1: 设置环境变量")
        print("   Windows PowerShell: $env:HF_TOKEN = 'your_token'")
        print("   Windows CMD: set HF_TOKEN=your_token")
        print("   Linux/Mac: export HF_TOKEN='your_token'")
        print("")
        print("方法2: 使用 huggingface-cli 登录")
        print("   pip install huggingface_hub")
        print("   huggingface-cli login")
        print("   输入你的 token")
        
        print("\n" + "=" * 70)
    
    def check_huggingface_auth(self) -> bool:
        try:
            from huggingface_hub import HfApi, whoami
            
            token = os.environ.get("HF_TOKEN")
            if token:
                api = HfApi()
                try:
                    user = whoami(token=token)
                    print(f"✓ 已登录 Hugging Face: {user.get('name', user.get('email', 'Unknown'))}")
                    return True
                except Exception:
                    pass
            
            try:
                user = whoami()
                print(f"✓ 已登录 Hugging Face: {user.get('name', user.get('email', 'Unknown'))}")
                return True
            except Exception:
                pass
            
            print("✗ 未检测到 Hugging Face 登录状态")
            return False
            
        except ImportError:
            print("警告: huggingface_hub 未安装，无法检查登录状态")
            return True
    
    def _get_audio_duration(self, audio_array: np.ndarray, sample_rate: int) -> float:
        return len(audio_array) / sample_rate
    
    def _save_audio(self, audio_array: np.ndarray, sample_rate: int, 
                    output_path: Path, format: str) -> bool:
        try:
            if format == 'wav':
                sf.write(output_path, audio_array, sample_rate, format='WAV')
                return True
            elif format == 'flac':
                sf.write(output_path, audio_array, sample_rate, format='FLAC')
                return True
            elif format == 'mp3':
                temp_wav = output_path.with_suffix('.wav')
                sf.write(temp_wav, audio_array, sample_rate, format='WAV')
                
                if self._check_ffmpeg():
                    codec = self.config.ffmpeg_codecs.get('mp3', '')
                    cmd = ['ffmpeg', '-i', str(temp_wav), '-y']
                    if codec:
                        cmd.extend(codec.split())
                    cmd.append(str(output_path))
                    
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    temp_wav.unlink()
                    return result.returncode == 0
                else:
                    print("警告: FFmpeg 未安装，无法保存 MP3 格式")
                    shutil.move(temp_wav, output_path.with_suffix('.wav'))
                    return False
            else:
                sf.write(output_path, audio_array, sample_rate)
                return True
                
        except Exception as e:
            print(f"保存音频失败: {e}")
            return False
    
    def download_language(self, lang_config: Dict) -> Tuple[List[Dict], float]:
        lang_code = lang_config['code']
        lang_name = lang_config['name']
        hf_config = lang_config.get('hf_config', lang_code)
        samples_needed = lang_config['samples']
        
        print(f"\n{'='*60}")
        print(f"下载语言: {lang_name} ({lang_code})")
        print(f"{'='*60}")
        print(f"需要样本数: {samples_needed}")
        print(f"时长范围: {self.config.min_duration}-{self.config.max_duration} 秒")
        
        if not DATASETS_AVAILABLE:
            print("错误: datasets 库未安装，请运行: pip install datasets")
            return [], 0.0
        
        selected_samples = []
        total_duration = 0.0
        
        lang_dir = self.config.raw_audio_dir / lang_code
        
        existing_files = list(lang_dir.glob("*"))
        if existing_files:
            print(f"警告: 目录 {lang_dir} 已存在 {len(existing_files)} 个文件")
            print("这些文件将被保留，新下载的文件会追加")
        
        print(f"\n正在加载数据集 (streaming={self.config.hf_use_streaming})...")
        
        try:
            if self.config.hf_use_streaming:
                dataset = load_dataset(
                    self.config.dataset_version,
                    hf_config,
                    split="train+validation+test",
                    streaming=True,
                    cache_dir=str(self.config.cache_dir),
                    trust_remote_code=True
                )
            else:
                dataset = load_dataset(
                    self.config.dataset_version,
                    hf_config,
                    split="train+validation+test",
                    cache_dir=str(self.config.cache_dir),
                    trust_remote_code=True
                )
            
            print(f"数据集加载成功!")
            
        except Exception as e:
            error_msg = str(e)
            print(f"加载数据集失败: {e}")
            
            if "gated" in error_msg.lower() or "access" in error_msg.lower():
                print("\n" + "!" * 60)
                print("! 访问被拒绝！请完成以下步骤:")
                print(f"! 1. 访问: https://huggingface.co/datasets/{self.config.dataset_version}")
                print("! 2. 点击 'Access repository' 按钮")
                print("! 3. 接受使用条款")
                print("! 4. 确保已登录 Hugging Face 账号")
                print("!" * 60)
            
            return [], 0.0
        
        print(f"\n开始筛选音频文件...")
        
        samples_per_format = samples_needed // len(self.config.formats)
        format_counts = {fmt: 0 for fmt in self.config.formats}
        format_targets = {fmt: samples_per_format for fmt in self.config.formats}
        
        remaining = samples_needed - samples_per_format * len(self.config.formats)
        for i in range(remaining):
            fmt = list(self.config.formats)[i % len(self.config.formats)]
            format_targets[fmt] += 1
        
        print(f"格式目标: {format_targets}")
        
        count = 0
        skipped_count = 0
        
        for idx, sample in enumerate(dataset):
            if len(selected_samples) >= samples_needed:
                break
            
            count += 1
            
            if count % 100 == 0:
                print(f"  已检查 {count} 个样本, 已选择 {len(selected_samples)} 个")
            
            audio = sample.get('audio', {})
            if not audio:
                skipped_count += 1
                continue
            
            audio_array = audio.get('array', np.array([]))
            sr = audio.get('sampling_rate', self.config.sample_rate)
            
            if len(audio_array) == 0:
                skipped_count += 1
                continue
            
            duration = self._get_audio_duration(audio_array, sr)
            
            if duration < self.config.min_duration or duration > self.config.max_duration:
                skipped_count += 1
                continue
            
            available_formats = [
                fmt for fmt in self.config.formats 
                if format_counts[fmt] < format_targets[fmt]
            ]
            
            if not available_formats:
                break
            
            target_format = random.choice(available_formats) if len(available_formats) > 1 else available_formats[0]
            
            audio_id = f"{lang_code}_{uuid.uuid4().hex[:8]}"
            filename = f"{audio_id}.{target_format}"
            output_path = lang_dir / filename
            
            if sr != self.config.sample_rate:
                try:
                    import librosa
                    audio_array = librosa.resample(audio_array, orig_sr=sr, target_sr=self.config.sample_rate)
                    sr = self.config.sample_rate
                except ImportError:
                    pass
            
            if self._save_audio(audio_array, sr, output_path, target_format):
                selected_samples.append({
                    'audio_id': audio_id,
                    'lang': lang_code,
                    'lang_name': lang_name,
                    'file_path': output_path,
                    'format': target_format,
                    'duration': duration,
                    'text': sample.get('sentence', sample.get('text', ''))
                })
                
                format_counts[target_format] += 1
                total_duration += duration
                
                if len(selected_samples) % 50 == 0:
                    print(f"  ✓ 已下载 {len(selected_samples)}/{samples_needed} 个样本 "
                          f"(总时长: {total_duration:.1f}秒)")
        
        print(f"\n{'='*60}")
        print(f"{lang_name} 下载完成")
        print(f"{'='*60}")
        print(f"检查样本数: {count}")
        print(f"跳过样本数: {skipped_count}")
        print(f"成功保存: {len(selected_samples)}")
        print(f"总时长: {total_duration:.1f} 秒 = {total_duration/60:.1f} 分钟")
        print(f"格式分布: {format_counts}")
        
        return selected_samples, total_duration
    
    def download_all(self) -> Tuple[List[Dict], float]:
        print("=" * 70)
        print("Common Voice 数据集下载器")
        print("=" * 70)
        
        if not self.check_huggingface_auth():
            print("\n请先登录 Hugging Face 账号!")
            self.print_setup_instructions()
            return [], 0.0
        
        all_samples = []
        total_duration = 0.0
        
        for lang_config in self.config.languages:
            samples, duration = self.download_language(lang_config)
            all_samples.extend(samples)
            total_duration += duration
            
            if len(samples) < lang_config['samples']:
                print(f"\n⚠️  警告: {lang_config['name']} 只下载了 {len(samples)} 个样本, "
                      f"目标是 {lang_config['samples']} 个")
        
        print("\n" + "=" * 70)
        print("全部下载完成!")
        print("=" * 70)
        print(f"总样本数: {len(all_samples)}")
        print(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时")
        
        if len(all_samples) >= self.config.total_samples:
            print(f"✓ 样本数满足要求 (≥ {self.config.total_samples})")
        else:
            print(f"✗ 样本数不足 (当前: {len(all_samples)}, 需要: {self.config.total_samples})")
        
        if total_duration >= self.config.total_hours * 3600:
            print(f"✓ 总时长满足要求 (≥ {self.config.total_hours} 小时)")
        else:
            print(f"✗ 总时长不足 (当前: {total_duration/3600:.2f} 小时, 需要: {self.config.total_hours} 小时)")
        
        return all_samples, total_duration
    
    def generate_labels(self, samples: List[Dict]) -> Path:
        labels_path = self.config.output_dir / "lang_labels.csv"
        
        print(f"\n生成标签文件: {labels_path}")
        
        with open(labels_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['audio_id', 'lang'])
            
            for sample in samples:
                writer.writerow([sample['audio_id'], sample['lang']])
        
        print(f"  共写入 {len(samples)} 条标签记录")
        return labels_path
    
    def generate_statistics(self, samples: List[Dict], total_duration: float) -> Path:
        stats_path = self.config.output_dir / "statistics.txt"
        
        from collections import defaultdict
        lang_stats = defaultdict(lambda: {'count': 0, 'duration': 0, 'formats': defaultdict(lambda: {'count': 0, 'duration': 0})})
        
        for sample in samples:
            lang = sample['lang']
            fmt = sample['format']
            lang_stats[lang]['count'] += 1
            lang_stats[lang]['duration'] += sample['duration']
            lang_stats[lang]['formats'][fmt]['count'] += 1
            lang_stats[lang]['formats'][fmt]['duration'] += sample['duration']
        
        with open(stats_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("Common Voice 数据集统计信息\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"数据源: {self.config.dataset_version}\n")
            f.write(f"总样本数: {len(samples)}\n")
            f.write(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时\n")
            f.write(f"时长范围: {self.config.min_duration}-{self.config.max_duration} 秒\n\n")
            
            f.write("各语言统计:\n")
            for lang in self.config.languages:
                code = lang['code']
                name = lang['name']
                stats = lang_stats[code]
                f.write(f"\n  {name} ({code}):\n")
                f.write(f"    样本数: {stats['count']}\n")
                f.write(f"    总时长: {stats['duration']:.1f} 秒\n")
                f.write(f"    格式分布:\n")
                for fmt, fmt_stats in stats['formats'].items():
                    f.write(f"      {fmt}: {fmt_stats['count']} 个文件, {fmt_stats['duration']:.1f} 秒\n")
            
            f.write("\n" + "=" * 60 + "\n")
            f.write("配置信息\n")
            f.write("=" * 60 + "\n")
            f.write(f"目标语言数: {len(self.config.languages)}\n")
            f.write(f"目标格式数: {len(self.config.formats)}\n")
            f.write(f"目标总样本数: {self.config.total_samples}\n")
            f.write(f"目标总时长: {self.config.total_hours} 小时\n")
        
        print(f"统计信息已保存到: {stats_path}")
        return stats_path


import random


def main():
    parser = argparse.ArgumentParser(
        description='Common Voice 数据集下载器 - 使用 Hugging Face Datasets',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  1. 查看设置说明:
     python download_common_voice.py --instruction
  
  2. 检查登录状态:
     python download_common_voice.py --check
  
  3. 下载所有数据:
     python download_common_voice.py --download
  
  4. 完整流程:
     python download_common_voice.py --download --labels
        '''
    )
    
    parser.add_argument('--config', '-c', default='config.yaml',
                        help='配置文件路径 (默认: config.yaml)')
    parser.add_argument('--instruction', '-i', action='store_true',
                        help='显示设置说明')
    parser.add_argument('--check', action='store_true',
                        help='检查 Hugging Face 登录状态')
    parser.add_argument('--download', '-d', action='store_true',
                        help='下载数据集')
    parser.add_argument('--labels', '-l', action='store_true',
                        help='生成标签文件 (需要已下载数据)')
    
    args = parser.parse_args()
    
    try:
        config = Config(args.config)
    except FileNotFoundError:
        print(f"错误: 找不到配置文件: {args.config}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 读取配置文件失败: {e}")
        sys.exit(1)
    
    downloader = CommonVoiceDownloader(config)
    
    if args.instruction or len(sys.argv) == 1:
        downloader.print_setup_instructions()
        return
    
    if args.check:
        print("\n检查 Hugging Face 登录状态...")
        downloader.check_huggingface_auth()
        return
    
    all_samples = []
    total_duration = 0.0
    
    if args.download:
        all_samples, total_duration = downloader.download_all()
    
    if args.labels and all_samples:
        downloader.generate_labels(all_samples)
        downloader.generate_statistics(all_samples, total_duration)
    
    if args.download and all_samples:
        print("\n" + "=" * 70)
        print("处理完成!")
        print("=" * 70)
        print(f"\n原始音频目录: {config.raw_audio_dir.absolute()}")
        print(f"标签文件: {config.output_dir / 'lang_labels.csv'}")
        print(f"统计信息: {config.output_dir / 'statistics.txt'}")


if __name__ == "__main__":
    main()
