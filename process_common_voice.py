#!/usr/bin/env python3
"""
Common Voice 数据集处理脚本
从Common Voice下载并处理语音数据，支持多语言、多格式转换
"""

import os
import sys
import csv
import tarfile
import subprocess
import shutil
import argparse
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import yaml
import pandas as pd
import mutagen
from mutagen.mp3 import MP3
from mutagen.wave import WAVE
from mutagen.flac import FLAC


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.version = self.config['dataset']['version']
        self.base_url = self.config['dataset']['base_url']
        self.languages = self.config['languages']
        self.min_duration = self.config['audio']['min_duration']
        self.max_duration = self.config['audio']['max_duration']
        self.total_samples = self.config['audio']['total_samples']
        self.total_hours = self.config['audio']['total_hours']
        self.formats = self.config['formats']
        self.raw_audio_dir = Path(self.config['paths']['raw_audio_dir'])
        self.download_dir = Path(self.config['paths']['download_dir'])
        self.output_dir = Path(self.config['paths']['output_dir'])
        self.ffmpeg_enabled = self.config['ffmpeg']['enabled']
        self.ffmpeg_codecs = {
            'mp3': self.config['ffmpeg']['codec_mp3'],
            'wav': self.config['ffmpeg']['codec_wav'],
            'flac': self.config['ffmpeg']['codec_flac']
        }


class AudioProcessor:
    def __init__(self, config: Config):
        self.config = config
        self._ensure_directories()
    
    def _ensure_directories(self):
        self.config.raw_audio_dir.mkdir(parents=True, exist_ok=True)
        self.config.download_dir.mkdir(parents=True, exist_ok=True)
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_download_url(self, lang_code: str) -> str:
        return f"{self.config.base_url}/{self.config.version}/{lang_code}.tar.gz"
    
    def _check_ffmpeg(self) -> bool:
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                    capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def _get_audio_duration(self, file_path: Path) -> float:
        try:
            if file_path.suffix.lower() == '.mp3':
                audio = MP3(file_path)
                return audio.info.length
            elif file_path.suffix.lower() == '.wav':
                audio = WAVE(file_path)
                return audio.info.length
            elif file_path.suffix.lower() == '.flac':
                audio = FLAC(file_path)
                return audio.info.length
            else:
                return 0.0
        except Exception as e:
            print(f"Warning: Could not read duration from {file_path}: {e}")
            return 0.0
    
    def _convert_audio(self, source_path: Path, target_path: Path, 
                        target_format: str) -> bool:
        if not self.config.ffmpeg_enabled:
            print("FFmpeg is disabled in config")
            return False
        
        if not self._check_ffmpeg():
            print("FFmpeg is not installed. Please install FFmpeg first.")
            print("Download from: https://ffmpeg.org/download.html")
            return False
        
        codec = self.config.ffmpeg_codecs.get(target_format, '')
        cmd = ['ffmpeg', '-i', str(source_path), '-y']
        if codec:
            cmd.extend(codec.split())
        cmd.append(str(target_path))
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            print(f"Error converting {source_path} to {target_format}: {e}")
            return False
    
    def _extract_tarball(self, tar_path: Path, extract_to: Path) -> bool:
        try:
            with tarfile.open(tar_path, 'r:gz') as tar:
                tar.extractall(path=extract_to)
            return True
        except Exception as e:
            print(f"Error extracting {tar_path}: {e}")
            return False
    
    def print_download_instructions(self):
        print("=" * 60)
        print("Common Voice 数据集下载说明")
        print("=" * 60)
        print("\n由于Common Voice数据集需要邮箱验证才能下载，")
        print("请按照以下步骤手动下载数据：\n")
        
        print("步骤1: 访问Common Voice官网")
        print("  网址: https://commonvoice.mozilla.org/datasets")
        print()
        
        print("步骤2: 选择版本和语言")
        print(f"  推荐版本: {self.config.version}")
        print("  需要下载的语言:")
        for lang in self.config.languages:
            print(f"    - {lang['name']} ({lang['code']})")
        print()
        
        print("步骤3: 输入邮箱地址并下载")
        print("  下载的文件格式为: [语言代码].tar.gz")
        print(f"  例如: en.tar.gz, zh-CN.tar.gz, fr.tar.gz")
        print()
        
        print("步骤4: 将下载的文件放到以下目录")
        print(f"  {self.config.download_dir.absolute()}")
        print()
        
        print("下载链接格式（参考）:")
        for lang in self.config.languages:
            print(f"  {lang['name']}: {self._get_download_url(lang['code'])}")
        print()
        
        print("=" * 60)
    
    def check_downloaded_files(self) -> Dict[str, bool]:
        status = {}
        for lang in self.config.languages:
            tar_path = self.config.download_dir / f"{lang['code']}.tar.gz"
            status[lang['code']] = tar_path.exists()
        return status
    
    def extract_all(self):
        print("\n开始解压数据集...")
        for lang in self.config.languages:
            tar_path = self.config.download_dir / f"{lang['code']}.tar.gz"
            if not tar_path.exists():
                print(f"警告: 未找到 {lang['name']} 的压缩包: {tar_path}")
                continue
            
            extract_dir = self.config.download_dir / lang['code']
            print(f"正在解压 {lang['name']} 数据...")
            
            if self._extract_tarball(tar_path, extract_dir):
                print(f"  成功解压到: {extract_dir}")
            else:
                print(f"  解压失败: {lang['name']}")
    
    def load_metadata(self, lang_code: str) -> Optional[pd.DataFrame]:
        extract_dir = self.config.download_dir / lang_code
        
        validated_path = extract_dir / lang_code / "validated.tsv"
        if validated_path.exists():
            try:
                df = pd.read_csv(validated_path, sep='\t', low_memory=False)
                print(f"  加载已验证数据: {len(df)} 条记录")
                return df
            except Exception as e:
                print(f"  读取 validated.tsv 失败: {e}")
        
        for tsv_name in ["train.tsv", "test.tsv", "dev.tsv", "other.tsv"]:
            tsv_path = extract_dir / lang_code / tsv_name
            if tsv_path.exists():
                try:
                    df = pd.read_csv(tsv_path, sep='\t', low_memory=False)
                    print(f"  加载 {tsv_name}: {len(df)} 条记录")
                    return df
                except Exception as e:
                    print(f"  读取 {tsv_name} 失败: {e}")
        
        return None
    
    def process_language(self, lang_config: Dict) -> Tuple[List[Dict], float]:
        lang_code = lang_config['code']
        lang_name = lang_config['name']
        samples_needed = lang_config['samples']
        
        print(f"\n处理语言: {lang_name} ({lang_code})")
        print(f"需要样本数: {samples_needed}")
        
        df = self.load_metadata(lang_code)
        if df is None:
            print(f"警告: 无法加载 {lang_name} 的元数据")
            return [], 0.0
        
        extract_dir = self.config.download_dir / lang_code / lang_code / "clips"
        if not extract_dir.exists():
            print(f"警告: 音频目录不存在: {extract_dir}")
            return [], 0.0
        
        selected_samples = []
        total_duration = 0.0
        
        print(f"筛选音频文件 (时长 {self.config.min_duration}-{self.config.max_duration} 秒)...")
        
        for idx, row in df.iterrows():
            if len(selected_samples) >= samples_needed:
                break
            
            audio_filename = row.get('path', '')
            if not audio_filename:
                continue
            
            if not audio_filename.endswith('.mp3'):
                audio_filename = audio_filename + '.mp3'
            
            source_path = extract_dir / audio_filename
            
            if not source_path.exists():
                continue
            
            duration = self._get_audio_duration(source_path)
            if self.config.min_duration <= duration <= self.config.max_duration:
                audio_id = Path(audio_filename).stem
                
                selected_samples.append({
                    'audio_id': audio_id,
                    'lang': lang_code,
                    'lang_name': lang_name,
                    'source_path': source_path,
                    'duration': duration,
                    'text': row.get('text', '')
                })
                total_duration += duration
        
        print(f"已选择 {len(selected_samples)} 个音频，总时长: {total_duration:.1f} 秒")
        return selected_samples, total_duration
    
    def convert_and_copy(self, samples: List[Dict], lang_code: str) -> List[Dict]:
        if not samples:
            return []
        
        lang_output_dir = self.config.raw_audio_dir / lang_code
        lang_output_dir.mkdir(parents=True, exist_ok=True)
        
        processed_samples = []
        samples_per_format = len(samples) // len(self.config.formats)
        format_assignments = []
        
        for i, fmt in enumerate(self.config.formats):
            start = i * samples_per_format
            end = start + samples_per_format if i < len(self.config.formats) - 1 else len(samples)
            format_assignments.append((fmt, start, end))
        
        print(f"\n转换和复制音频文件到 {lang_output_dir}...")
        print(f"格式分配:")
        for fmt, start, end in format_assignments:
            print(f"  {fmt}: {end - start} 个文件")
        
        for fmt_idx, (target_format, start, end) in enumerate(format_assignments):
            for sample_idx in range(start, end):
                sample = samples[sample_idx]
                source_path = sample['source_path']
                audio_id = sample['audio_id']
                
                target_filename = f"{audio_id}.{target_format}"
                target_path = lang_output_dir / target_filename
                
                success = True
                
                if source_path.suffix.lower() == f'.{target_format}':
                    shutil.copy2(source_path, target_path)
                else:
                    if self.config.ffmpeg_enabled:
                        success = self._convert_audio(source_path, target_path, target_format)
                    else:
                        print(f"警告: FFmpeg未启用，无法转换格式，跳过: {source_path}")
                        continue
                
                if success and target_path.exists():
                    new_duration = self._get_audio_duration(target_path)
                    processed_sample = sample.copy()
                    processed_sample['file_path'] = target_path
                    processed_sample['format'] = target_format
                    processed_sample['duration'] = new_duration if new_duration > 0 else sample['duration']
                    processed_samples.append(processed_sample)
                    
                    if (len(processed_samples) % 100) == 0:
                        print(f"  已处理 {len(processed_samples)} 个文件...")
        
        return processed_samples
    
    def generate_labels(self, all_samples: List[Dict], 
                        output_path: Optional[Path] = None) -> Path:
        if output_path is None:
            output_path = self.config.output_dir / "lang_labels.csv"
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"\n生成标签文件: {output_path}")
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['audio_id', 'lang'])
            
            for sample in all_samples:
                writer.writerow([sample['audio_id'], sample['lang']])
        
        print(f"  共写入 {len(all_samples)} 条标签记录")
        return output_path
    
    def generate_statistics(self, all_samples: List[Dict], total_duration: float):
        print("\n" + "=" * 60)
        print("处理统计信息")
        print("=" * 60)
        
        print(f"\n总样本数: {len(all_samples)}")
        print(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时")
        
        lang_stats = {}
        for sample in all_samples:
            lang = sample['lang']
            fmt = sample['format']
            if lang not in lang_stats:
                lang_stats[lang] = {'count': 0, 'duration': 0, 'formats': {}}
            if fmt not in lang_stats[lang]['formats']:
                lang_stats[lang]['formats'][fmt] = {'count': 0, 'duration': 0}
            
            lang_stats[lang]['count'] += 1
            lang_stats[lang]['duration'] += sample['duration']
            lang_stats[lang]['formats'][fmt]['count'] += 1
            lang_stats[lang]['formats'][fmt]['duration'] += sample['duration']
        
        print("\n各语言统计:")
        for lang in self.config.languages:
            code = lang['code']
            name = lang['name']
            stats = lang_stats.get(code, {'count': 0, 'duration': 0, 'formats': {}})
            print(f"\n  {name} ({code}):")
            print(f"    样本数: {stats['count']}")
            print(f"    总时长: {stats['duration']:.1f} 秒")
            print(f"    格式分布:")
            for fmt, fmt_stats in stats['formats'].items():
                print(f"      {fmt}: {fmt_stats['count']} 个文件, {fmt_stats['duration']:.1f} 秒")
        
        if len(all_samples) >= self.config.total_samples:
            print(f"\n✓ 样本数满足要求 (≥ {self.config.total_samples})")
        else:
            print(f"\n✗ 样本数不足 (当前: {len(all_samples)}, 需要: {self.config.total_samples})")
        
        if total_duration >= self.config.total_hours * 3600:
            print(f"✓ 总时长满足要求 (≥ {self.config.total_hours} 小时)")
        else:
            print(f"✗ 总时长不足 (当前: {total_duration/3600:.2f} 小时, 需要: {self.config.total_hours} 小时)")
        
        stats_file = self.config.output_dir / "statistics.txt"
        with open(stats_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("处理统计信息\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"总样本数: {len(all_samples)}\n")
            f.write(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时\n\n")
            f.write("各语言统计:\n")
            for lang in self.config.languages:
                code = lang['code']
                name = lang['name']
                stats = lang_stats.get(code, {'count': 0, 'duration': 0, 'formats': {}})
                f.write(f"\n  {name} ({code}):\n")
                f.write(f"    样本数: {stats['count']}\n")
                f.write(f"    总时长: {stats['duration']:.1f} 秒\n")
                f.write(f"    格式分布:\n")
                for fmt, fmt_stats in stats['formats'].items():
                    f.write(f"      {fmt}: {fmt_stats['count']} 个文件, {fmt_stats['duration']:.1f} 秒\n")
        
        print(f"\n统计信息已保存到: {stats_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Common Voice 数据集处理工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  1. 查看下载说明:
     python process_common_voice.py --instruction
  
  2. 检查已下载的文件:
     python process_common_voice.py --check
  
  3. 解压下载的压缩包:
     python process_common_voice.py --extract
  
  4. 完整处理流程:
     python process_common_voice.py --process
  
  5. 所有步骤:
     python process_common_voice.py --extract --process
        '''
    )
    
    parser.add_argument('--config', '-c', default='config.yaml',
                        help='配置文件路径 (默认: config.yaml)')
    parser.add_argument('--instruction', '-i', action='store_true',
                        help='显示下载说明')
    parser.add_argument('--check', action='store_true',
                        help='检查已下载的文件')
    parser.add_argument('--extract', '-e', action='store_true',
                        help='解压下载的压缩包')
    parser.add_argument('--process', '-p', action='store_true',
                        help='处理音频文件（筛选、转换、生成标签）')
    
    args = parser.parse_args()
    
    try:
        config = Config(args.config)
    except FileNotFoundError:
        print(f"错误: 找不到配置文件: {args.config}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 读取配置文件失败: {e}")
        sys.exit(1)
    
    processor = AudioProcessor(config)
    
    if args.instruction or len(sys.argv) == 1:
        processor.print_download_instructions()
        return
    
    if args.check:
        print("\n检查下载状态...")
        status = processor.check_downloaded_files()
        for lang in config.languages:
            code = lang['code']
            name = lang['name']
            if status.get(code, False):
                print(f"  ✓ {name}: 已下载")
            else:
                print(f"  ✗ {name}: 未找到")
        return
    
    if args.extract:
        processor.extract_all()
    
    if args.process:
        all_samples = []
        total_duration = 0.0
        
        print("\n" + "=" * 60)
        print("开始处理音频数据")
        print("=" * 60)
        
        for lang_config in config.languages:
            samples, duration = processor.process_language(lang_config)
            processed = processor.convert_and_copy(samples, lang_config['code'])
            all_samples.extend(processed)
            
            for sample in processed:
                total_duration += sample['duration']
        
        if all_samples:
            processor.generate_labels(all_samples)
            processor.generate_statistics(all_samples, total_duration)
            
            print("\n" + "=" * 60)
            print("处理完成!")
            print("=" * 60)
            print(f"\n原始音频目录: {config.raw_audio_dir.absolute()}")
            print(f"标签文件: {config.output_dir / 'lang_labels.csv'}")
            print(f"统计信息: {config.output_dir / 'statistics.txt'}")
        else:
            print("\n错误: 没有成功处理任何音频文件")
            print("请确保:")
            print("  1. 已下载数据集压缩包到 downloads/ 目录")
            print("  2. 已执行 --extract 解压数据")
            print("  3. 检查 FFmpeg 是否已安装（用于格式转换）")


if __name__ == "__main__":
    main()
