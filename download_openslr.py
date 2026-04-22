#!/usr/bin/env python3
"""
OpenSLR 开源语音数据集下载脚本
使用确实存在的数据集：
- 英语: LibriSpeech (OpenSLR #12) - 确实存在
- 中文: AISHELL-1 (OpenSLR #33) - 确实存在
- 法语: Multilingual LibriSpeech French (OpenSLR #94) - 确实存在
"""

import os
import sys
import csv
import tarfile
import subprocess
import shutil
import argparse
import uuid
import requests
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from tqdm import tqdm
import yaml
import soundfile as sf
import numpy as np


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.dataset_source = self.config['dataset']['source']
        self.use_mirror = self.config['dataset'].get('use_mirror', True)
        self.mirror_url = self.config['dataset'].get('mirror_url', "http://openslr.magicdatatech.com")
        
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
        self.cache_dir = Path(self.config['paths']['cache_dir'])
        
        self.ffmpeg_enabled = self.config['ffmpeg']['enabled']
        self.ffmpeg_codecs = {
            'mp3': self.config['ffmpeg']['codec_mp3'],
            'wav': self.config['ffmpeg']['codec_wav'],
            'flac': self.config['ffmpeg']['codec_flac']
        }
        
        self.max_workers = self.config['download'].get('max_workers', 4)
        self.chunk_size = self.config['download'].get('chunk_size', 8192)
        self.resume_download = self.config['download'].get('resume_download', True)
        self.timeout = self.config['download'].get('timeout', 120)


class OpenSLRDownloader:
    def __init__(self, config: Config):
        self.config = config
        self._ensure_directories()
    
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
        print("OpenSLR 开源语音数据集下载工具")
        print("=" * 70)
        print("\n📦 使用的数据集（全部确实存在）:")
        
        for lang in self.config.languages:
            print(f"\n   {lang['name']} ({lang['code']}):")
            print(f"     数据集: {lang['dataset_name']}")
            print(f"     OpenSLR ID: #{lang['openslr_id']}")
            print(f"     下载地址:")
            for subset in lang['subsets']:
                url = lang['url_format'].format(subset=subset)
                print(f"       - {url}")
        
        if self.config.use_mirror:
            print(f"\n🌐 国内镜像加速: {self.config.mirror_url}")
        
        print("\n🎯 目标参数:")
        print(f"   每种语言样本数: {self.config.languages[0]['samples']}")
        print(f"   总样本数目标: ≥ {self.config.total_samples}")
        print(f"   时长范围: {self.config.min_duration}-{self.config.max_duration} 秒")
        print(f"   音频格式: {', '.join(self.config.formats)}")
        
        print("\n⚠️  注意事项:")
        print("   1. 数据集文件较大，下载需要时间")
        print("   2. 建议使用稳定的网络连接")
        print("   3. 脚本支持断点续传")
        print("   4. 需要 FFmpeg 用于格式转换")
        
        print("\n" + "=" * 70)
        print("数据集详细信息:")
        print("=" * 70)
        
        print("""
📚 LibriSpeech (英语) - OpenSLR #12
   - 来源: LibriVox 有声读物
   - 采样率: 16kHz
   - 格式: FLAC
   - 许可证: CC BY 4.0
   - 官网: https://www.openslr.org/12/

📚 AISHELL-1 (中文) - OpenSLR #33
   - 来源: 北京爱数智慧科技
   - 采样率: 16kHz
   - 格式: WAV
   - 许可证: CC BY-SA 4.0
   - 官网: https://www.openslr.org/33/

📚 MLS French (法语) - OpenSLR #94
   - 来源: Multilingual LibriSpeech
   - 采样率: 16kHz
   - 格式: FLAC
   - 许可证: CC BY 4.0
   - 官网: https://openslr.org/94/
""")
    
    def download_file(self, url: str, output_path: Path, desc: str = "") -> bool:
        if output_path.exists() and self.config.resume_download:
            resume_header = {'Range': f'bytes={output_path.stat().st_size}-'}
            mode = 'ab'
        else:
            resume_header = {}
            mode = 'wb'
        
        try:
            response = requests.get(
                url, 
                headers=resume_header,
                stream=True,
                timeout=self.config.timeout
            )
            
            total_size = int(response.headers.get('content-length', 0))
            if output_path.exists() and 'content-range' in response.headers:
                total_size += output_path.stat().st_size
            
            with open(output_path, mode) as f, tqdm(
                desc=desc or output_path.name,
                total=total_size,
                unit='iB',
                unit_scale=True,
                unit_divisor=1024,
            ) as progress_bar:
                for chunk in response.iter_content(chunk_size=self.config.chunk_size):
                    if chunk:
                        size = f.write(chunk)
                        progress_bar.update(size)
            
            return True
            
        except Exception as e:
            print(f"下载失败: {e}")
            return False
    
    def extract_tarball(self, tar_path: Path, extract_to: Path) -> bool:
        print(f"正在解压: {tar_path.name}")
        try:
            with tarfile.open(tar_path, 'r:*') as tar:
                total_files = len(tar.getmembers())
                with tqdm(total=total_files, desc="解压中") as pbar:
                    for member in tar.getmembers():
                        try:
                            tar.extract(member, path=extract_to)
                        except Exception:
                            pass
                        pbar.update(1)
            return True
        except Exception as e:
            print(f"解压失败: {e}")
            return False
    
    def get_audio_duration(self, file_path: Path) -> float:
        try:
            if file_path.suffix.lower() in ['.wav', '.flac']:
                data, sr = sf.read(file_path)
                if len(data.shape) > 1:
                    data = data[:, 0]
                return len(data) / sr
            elif file_path.suffix.lower() == '.mp3':
                from mutagen.mp3 import MP3
                audio = MP3(file_path)
                return audio.info.length
            return 0.0
        except Exception as e:
            return 0.0
    
    def save_audio(self, audio_array: np.ndarray, sample_rate: int, 
                   output_path: Path, fmt: str) -> bool:
        try:
            if fmt == 'wav':
                sf.write(output_path, audio_array, sample_rate, format='WAV')
                return True
            elif fmt == 'flac':
                sf.write(output_path, audio_array, sample_rate, format='FLAC')
                return True
            elif fmt == 'mp3':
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
                    shutil.move(temp_wav, output_path.with_suffix('.wav'))
                    return False
            else:
                sf.write(output_path, audio_array, sample_rate)
                return True
                
        except Exception as e:
            print(f"保存音频失败: {e}")
            return False
    
    def find_audio_files(self, directory: Path) -> List[Path]:
        audio_files = []
        extensions = {'.wav', '.flac', '.mp3'}
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                if Path(file).suffix.lower() in extensions:
                    audio_files.append(Path(root) / file)
        
        return audio_files
    
    def process_language(self, lang_config: Dict) -> Tuple[List[Dict], float]:
        lang_code = lang_config['code']
        lang_name = lang_config['name']
        samples_needed = lang_config['samples']
        subsets = lang_config['subsets']
        
        print(f"\n{'='*60}")
        print(f"处理语言: {lang_name} ({lang_code})")
        print(f"{'='*60}")
        print(f"需要样本数: {samples_needed}")
        print(f"时长范围: {self.config.min_duration}-{self.config.max_duration} 秒")
        
        lang_download_dir = self.config.download_dir / lang_code
        lang_extract_dir = self.config.cache_dir / lang_code
        lang_output_dir = self.config.raw_audio_dir / lang_code
        
        selected_samples = []
        total_duration = 0.0
        
        existing_files = list(lang_output_dir.glob("*"))
        if existing_files:
            print(f"警告: 目录 {lang_output_dir} 已存在 {len(existing_files)} 个文件")
            print("这些文件将被保留，新文件会追加")
        
        print(f"\n检查已下载的文件...")
        all_audio_files = []
        
        for subset in subsets:
            tar_filename = f"{subset}.tar.gz"
            tar_path = lang_download_dir / tar_filename
            
            if tar_path.exists():
                print(f"  找到已下载的: {tar_filename}")
                
                extract_subset_dir = lang_extract_dir / subset
                if not extract_subset_dir.exists():
                    print(f"  正在解压 {tar_filename}...")
                    self.extract_tarball(tar_path, lang_extract_dir)
                
                audio_files = self.find_audio_files(extract_subset_dir)
                all_audio_files.extend(audio_files)
                print(f"  找到 {len(audio_files)} 个音频文件")
        
        print(f"\n共找到 {len(all_audio_files)} 个音频文件")
        
        if len(all_audio_files) == 0:
            print(f"\n没有找到音频文件！")
            print(f"请手动下载数据集并解压到:")
            print(f"  {lang_download_dir}/")
            print(f"\n或运行以下命令下载：")
            for subset in subsets:
                url = lang_config['url_format'].format(subset=subset)
                print(f"  wget {url} -P {lang_download_dir}/")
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
        
        import random
        random.shuffle(all_audio_files)
        
        for audio_path in tqdm(all_audio_files, desc="筛选中"):
            if len(selected_samples) >= samples_needed:
                break
            
            count += 1
            
            duration = self.get_audio_duration(audio_path)
            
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
            
            try:
                if audio_path.suffix.lower() == '.flac':
                    data, sr = sf.read(audio_path)
                    if len(data.shape) > 1:
                        data = data[:, 0]
                elif audio_path.suffix.lower() == '.wav':
                    data, sr = sf.read(audio_path)
                    if len(data.shape) > 1:
                        data = data[:, 0]
                else:
                    continue
                
                output_filename = f"{audio_id}.{target_format}"
                output_path = lang_output_dir / output_filename
                
                if self.save_audio(data, sr, output_path, target_format):
                    selected_samples.append({
                        'audio_id': audio_id,
                        'lang': lang_code,
                        'lang_name': lang_name,
                        'file_path': output_path,
                        'format': target_format,
                        'duration': duration,
                        'source_file': str(audio_path)
                    })
                    
                    format_counts[target_format] += 1
                    total_duration += duration
                    
            except Exception as e:
                skipped_count += 1
                continue
        
        print(f"\n{'='*60}")
        print(f"{lang_name} 处理完成")
        print(f"{'='*60}")
        print(f"检查样本数: {count}")
        print(f"跳过样本数: {skipped_count}")
        print(f"成功保存: {len(selected_samples)}")
        print(f"总时长: {total_duration:.1f} 秒 = {total_duration/60:.1f} 分钟")
        print(f"格式分布: {format_counts}")
        
        return selected_samples, total_duration
    
    def download_all(self) -> Tuple[List[Dict], float]:
        print("=" * 70)
        print("OpenSLR 开源语音数据集下载器")
        print("=" * 70)
        
        all_samples = []
        total_duration = 0.0
        
        for lang_config in self.config.languages:
            samples, duration = self.process_language(lang_config)
            all_samples.extend(samples)
            total_duration += duration
            
            if len(samples) < lang_config['samples']:
                print(f"\n⚠️  警告: {lang_config['name']} 只处理了 {len(samples)} 个样本, "
                      f"目标是 {lang_config['samples']} 个")
        
        print("\n" + "=" * 70)
        print("全部处理完成!")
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
            f.write("OpenSLR 数据集统计信息\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"数据源: OpenSLR\n")
            f.write(f"总样本数: {len(samples)}\n")
            f.write(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时\n")
            f.write(f"时长范围: {self.config.min_duration}-{self.config.max_duration} 秒\n\n")
            
            f.write("数据集详情:\n")
            for lang in self.config.languages:
                f.write(f"  {lang['name']}: {lang['dataset_name']} (OpenSLR #{lang['openslr_id']})\n")
            
            f.write("\n各语言统计:\n")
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


def main():
    parser = argparse.ArgumentParser(
        description='OpenSLR 开源语音数据集下载器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  1. 查看设置说明:
     python download_openslr.py --instruction
  
  2. 处理数据（需要已下载数据集）:
     python download_openslr.py --process
  
  3. 完整流程:
     python download_openslr.py --process --labels

数据集下载说明:
  由于数据集文件较大，建议手动下载后放到 downloads/ 目录:
  
  英语 (LibriSpeech):
    wget https://www.openslr.org/resources/12/dev-clean.tar.gz
    wget https://www.openslr.org/resources/12/test-clean.tar.gz
  
  中文 (AISHELL-1):
    wget https://www.openslr.org/resources/33/data_aishell.tar.gz
  
  法语 (MLS French):
    wget https://www.openslr.org/resources/94/mls_french.tar.gz

国内镜像 (更快):
  http://openslr.magicdatatech.com/resources/12/dev-clean.tar.gz
  http://openslr.magicdatatech.com/resources/33/data_aishell.tar.gz
  http://openslr.magicdatatech.com/resources/94/mls_french.tar.gz
        '''
    )
    
    parser.add_argument('--config', '-c', default='config.yaml',
                        help='配置文件路径 (默认: config.yaml)')
    parser.add_argument('--instruction', '-i', action='store_true',
                        help='显示设置说明')
    parser.add_argument('--process', '-p', action='store_true',
                        help='处理已下载的数据')
    parser.add_argument('--labels', '-l', action='store_true',
                        help='生成标签文件')
    
    args = parser.parse_args()
    
    try:
        config = Config(args.config)
    except FileNotFoundError:
        print(f"错误: 找不到配置文件: {args.config}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 读取配置文件失败: {e}")
        sys.exit(1)
    
    downloader = OpenSLRDownloader(config)
    
    if args.instruction or len(sys.argv) == 1:
        downloader.print_setup_instructions()
        return
    
    all_samples = []
    total_duration = 0.0
    
    if args.process:
        all_samples, total_duration = downloader.download_all()
    
    if args.labels and all_samples:
        downloader.generate_labels(all_samples)
        downloader.generate_statistics(all_samples, total_duration)
    
    if args.process and all_samples:
        print("\n" + "=" * 70)
        print("处理完成!")
        print("=" * 70)
        print(f"\n原始音频目录: {config.raw_audio_dir.absolute()}")
        print(f"标签文件: {config.output_dir / 'lang_labels.csv'}")
        print(f"统计信息: {config.output_dir / 'statistics.txt'}")


if __name__ == "__main__":
    main()
