#!/usr/bin/env python3
"""
模拟数据生成脚本
用于测试数据处理流程，生成符合要求的模拟音频数据
"""

import os
import sys
import csv
import random
import subprocess
import argparse
from pathlib import Path
from typing import List, Dict
import yaml


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.languages = self.config['languages']
        self.min_duration = self.config['audio']['min_duration']
        self.max_duration = self.config['audio']['max_duration']
        self.total_samples = self.config['audio']['total_samples']
        self.formats = self.config['formats']
        self.raw_audio_dir = Path(self.config['paths']['raw_audio_dir'])
        self.output_dir = Path(self.config['paths']['output_dir'])
        self.ffmpeg_codecs = {
            'mp3': self.config['ffmpeg']['codec_mp3'],
            'wav': self.config['ffmpeg']['codec_wav'],
            'flac': self.config['ffmpeg']['codec_flac']
        }


class MockDataGenerator:
    def __init__(self, config: Config):
        self.config = config
        self._ensure_directories()
    
    def _ensure_directories(self):
        self.config.raw_audio_dir.mkdir(parents=True, exist_ok=True)
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        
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
    
    def _generate_audio_id(self, lang_code: str, index: int) -> str:
        return f"{lang_code}_{index:06d}_{random.randint(1000, 9999)}"
    
    def _generate_audio_file(self, output_path: Path, duration: float, 
                              fmt: str) -> bool:
        if not self._check_ffmpeg():
            print("错误: FFmpeg 未安装。请先安装 FFmpeg 才能生成模拟音频。")
            print("下载地址: https://ffmpeg.org/download.html")
            return False
        
        if fmt == 'mp3':
            codec = '-codec:a libmp3lame -qscale:a 2'
        elif fmt == 'wav':
            codec = '-codec:a pcm_s16le'
        elif fmt == 'flac':
            codec = '-codec:a flac -compression_level 5'
        else:
            codec = ''
        
        cmd = [
            'ffmpeg', '-y', '-f', 'lavfi',
            '-i', f'sine=frequency=440:duration={duration}',
            '-af', 'volume=0.5'
        ]
        
        if codec:
            cmd.extend(codec.split())
        
        cmd.append(str(output_path))
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            return result.returncode == 0 and output_path.exists()
        except Exception as e:
            print(f"生成音频文件失败: {e}")
            return False
    
    def generate(self):
        print("=" * 60)
        print("模拟数据生成器")
        print("=" * 60)
        
        if not self._check_ffmpeg():
            print("\n错误: FFmpeg 未安装。")
            print("请先安装 FFmpeg: https://ffmpeg.org/download.html")
            return
        
        print(f"\n配置参数:")
        print(f"  语言: {[l['name'] for l in self.config.languages]}")
        print(f"  格式: {self.config.formats}")
        print(f"  时长范围: {self.config.min_duration}-{self.config.max_duration} 秒")
        print(f"  目标样本数: {self.config.total_samples}")
        
        all_samples = []
        total_duration = 0.0
        
        print("\n开始生成模拟音频文件...")
        
        for lang_config in self.config.languages:
            lang_code = lang_config['code']
            lang_name = lang_config['name']
            samples_needed = lang_config['samples']
            
            print(f"\n处理语言: {lang_name} ({lang_code})")
            print(f"  需要生成: {samples_needed} 个音频文件")
            
            lang_dir = self.config.raw_audio_dir / lang_code
            
            samples_per_format = samples_needed // len(self.config.formats)
            format_assignments = []
            
            for i, fmt in enumerate(self.config.formats):
                start = i * samples_per_format
                end = start + samples_per_format if i < len(self.config.formats) - 1 else samples_needed
                format_assignments.append((fmt, start, end))
            
            print(f"  格式分配:")
            for fmt, start, end in format_assignments:
                print(f"    {fmt}: {end - start} 个文件")
            
            for fmt_idx, (fmt, start, end) in enumerate(format_assignments):
                for i in range(start, end):
                    audio_id = self._generate_audio_id(lang_code, i)
                    duration = random.uniform(
                        self.config.min_duration, 
                        self.config.max_duration
                    )
                    
                    filename = f"{audio_id}.{fmt}"
                    output_path = lang_dir / filename
                    
                    if self._generate_audio_file(output_path, duration, fmt):
                        all_samples.append({
                            'audio_id': audio_id,
                            'lang': lang_code,
                            'lang_name': lang_name,
                            'file_path': output_path,
                            'format': fmt,
                            'duration': duration
                        })
                        total_duration += duration
                        
                        generated = len(all_samples)
                        if generated % 100 == 0:
                            print(f"  已生成 {generated} 个文件...")
                    else:
                        print(f"  警告: 生成文件失败: {filename}")
        
        print(f"\n生成完成!")
        print(f"  总文件数: {len(all_samples)}")
        print(f"  总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时")
        
        labels_path = self.config.output_dir / "lang_labels.csv"
        print(f"\n生成标签文件: {labels_path}")
        
        with open(labels_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['audio_id', 'lang'])
            
            for sample in all_samples:
                writer.writerow([sample['audio_id'], sample['lang']])
        
        print(f"  写入 {len(all_samples)} 条标签记录")
        
        stats_path = self.config.output_dir / "statistics.txt"
        print(f"\n生成统计文件: {stats_path}")
        
        with open(stats_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("模拟数据统计信息\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"总样本数: {len(all_samples)}\n")
            f.write(f"总时长: {total_duration:.1f} 秒 = {total_duration/3600:.2f} 小时\n")
            
            from collections import defaultdict
            lang_stats = defaultdict(lambda: {'count': 0, 'duration': 0, 'formats': defaultdict(lambda: {'count': 0, 'duration': 0})})
            
            for sample in all_samples:
                lang = sample['lang']
                fmt = sample['format']
                lang_stats[lang]['count'] += 1
                lang_stats[lang]['duration'] += sample['duration']
                lang_stats[lang]['formats'][fmt]['count'] += 1
                lang_stats[lang]['formats'][fmt]['duration'] += sample['duration']
            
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
        
        print("\n" + "=" * 60)
        print("模拟数据生成完成!")
        print("=" * 60)
        print(f"\n原始音频目录: {self.config.raw_audio_dir.absolute()}")
        print(f"标签文件: {labels_path}")
        print(f"统计文件: {stats_path}")
        
        print("\n验证结果:")
        if len(all_samples) >= self.config.total_samples:
            print(f"  ✓ 样本数满足要求 (≥ {self.config.total_samples})")
        else:
            print(f"  ✗ 样本数不足 (当前: {len(all_samples)}, 需要: {self.config.total_samples})")
        
        if total_duration >= self.config.total_samples * 5:
            print(f"  ✓ 总时长满足要求 (≥ {self.config.total_samples * 5 / 3600:.2f} 小时)")
        else:
            print(f"  ✗ 总时长不足 (当前: {total_duration/3600:.2f} 小时)")
        
        return all_samples


def main():
    parser = argparse.ArgumentParser(
        description='模拟数据生成器 - 用于测试数据处理流程',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  python generate_mock_data.py
        '''
    )
    
    parser.add_argument('--config', '-c', default='config.yaml',
                        help='配置文件路径 (默认: config.yaml)')
    
    args = parser.parse_args()
    
    try:
        config = Config(args.config)
    except FileNotFoundError:
        print(f"错误: 找不到配置文件: {args.config}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: 读取配置文件失败: {e}")
        sys.exit(1)
    
    generator = MockDataGenerator(config)
    generator.generate()


if __name__ == "__main__":
    main()
