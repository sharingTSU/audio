#!/usr/bin/env python3
"""
增强版交互式语音数据集处理工具
提供交互式配置、自动下载、实时进度显示等功能
"""

import os
import sys
import csv
import tarfile
import subprocess
import shutil
import time
import threading
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed

import yaml
import requests
from tqdm import tqdm
import soundfile as sf
import numpy as np


class Color(Enum):
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


def print_color(text: str, color: Color = Color.ENDC, bold: bool = False):
    prefix = color.value
    if bold:
        prefix += Color.BOLD.value
    print(f"{prefix}{text}{Color.ENDC.value}")


def print_header(text: str):
    print("\n" + "=" * 60)
    print_color(f"  {text}", Color.CYAN, bold=True)
    print("=" * 60)


def print_success(text: str):
    print_color(f"✓ {text}", Color.GREEN)


def print_warning(text: str):
    print_color(f"⚠ {text}", Color.WARNING)


def print_error(text: str):
    print_color(f"✗ {text}", Color.FAIL)


def print_info(text: str):
    print_color(f"ℹ {text}", Color.BLUE)


def input_choice(prompt: str, choices: List[str], default: int = 0) -> int:
    print(f"\n{prompt}")
    for i, choice in enumerate(choices, 1):
        print(f"   {i}. {choice}")
    
    while True:
        try:
            user_input = input(f"\n请选择 [{default + 1}]: ").strip()
            if not user_input:
                return default
            idx = int(user_input) - 1
            if 0 <= idx < len(choices):
                return idx
            else:
                print_warning(f"请输入 1 到 {len(choices)} 之间的数字")
        except ValueError:
            print_warning("请输入有效的数字")


def input_yes_no(prompt: str, default: bool = True) -> bool:
    default_str = "Y/n" if default else "y/N"
    while True:
        user_input = input(f"\n{prompt} [{default_str}]: ").strip().lower()
        if not user_input:
            return default
        if user_input in ['y', 'yes', '是']:
            return True
        if user_input in ['n', 'no', '否']:
            return False
        print_warning("请输入 y 或 n")


def input_int(prompt: str, default: int, min_val: int = None, max_val: int = None) -> int:
    while True:
        try:
            user_input = input(f"\n{prompt} [{default}]: ").strip()
            if not user_input:
                return default
            val = int(user_input)
            
            if min_val is not None and val < min_val:
                print_warning(f"值不能小于 {min_val}")
                continue
            if max_val is not None and val > max_val:
                print_warning(f"值不能大于 {max_val}")
                continue
            
            return val
        except ValueError:
            print_warning("请输入有效的整数")


def input_float(prompt: str, default: float, min_val: float = None, max_val: float = None) -> float:
    while True:
        try:
            user_input = input(f"\n{prompt} [{default}]: ").strip()
            if not user_input:
                return default
            val = float(user_input)
            
            if min_val is not None and val < min_val:
                print_warning(f"值不能小于 {min_val}")
                continue
            if max_val is not None and val > max_val:
                print_warning(f"值不能大于 {max_val}")
                continue
            
            return val
        except ValueError:
            print_warning("请输入有效的数字")


@dataclass
class DatasetInfo:
    code: str
    name: str
    openslr_id: int
    dataset_name: str
    subsets: List[str]
    url_format: str
    approx_size: str
    description: str


PRESET_DATASETS = {
    'en': DatasetInfo(
        code='en',
        name='英语',
        openslr_id=12,
        dataset_name='LibriSpeech',
        subsets=['dev-clean', 'test-clean'],
        url_format='https://www.openslr.org/resources/12/{subset}.tar.gz',
        approx_size='~700MB',
        description='来自 LibriVox 的英语有声读物朗读'
    ),
    'zh-CN': DatasetInfo(
        code='zh-CN',
        name='中文',
        openslr_id=33,
        dataset_name='AISHELL-1',
        subsets=['data_aishell'],
        url_format='https://www.openslr.org/resources/33/{subset}.tar.gz',
        approx_size='~15GB',
        description='北京爱数智慧科技的中文普通话语音'
    ),
    'fr': DatasetInfo(
        code='fr',
        name='法语',
        openslr_id=94,
        dataset_name='MLS French',
        subsets=['mls_french'],
        url_format='https://www.openslr.org/resources/94/{subset}.tar.gz',
        approx_size='~10GB+',
        description='Multilingual LibriSpeech 的法语音频'
    ),
    'de': DatasetInfo(
        code='de',
        name='德语',
        openslr_id=94,
        dataset_name='MLS German',
        subsets=['mls_german'],
        url_format='https://www.openslr.org/resources/94/{subset}.tar.gz',
        approx_size='~8GB+',
        description='Multilingual LibriSpeech 的德语音频'
    ),
    'es': DatasetInfo(
        code='es',
        name='西班牙语',
        openslr_id=94,
        dataset_name='MLS Spanish',
        subsets=['mls_spanish'],
        url_format='https://www.openslr.org/resources/94/{subset}.tar.gz',
        approx_size='~15GB+',
        description='Multilingual LibriSpeech 的西班牙语语音'
    )
}

PRESET_FORMATS = ['wav', 'mp3', 'flac']
PRESET_MIN_DURATION = 5
PRESET_MAX_DURATION = 30
PRESET_SAMPLES_PER_LANG = 350


class Spinner:
    def __init__(self, text: str = "处理中"):
        self.text = text
        self.spinner_chars = ['|', '/', '-', '\\']
        self.running = False
        self.thread = None
    
    def _spin(self):
        i = 0
        while self.running:
            char = self.spinner_chars[i % len(self.spinner_chars)]
            sys.stdout.write(f'\r  {char} {self.text}...')
            sys.stdout.flush()
            time.sleep(0.1)
            i += 1
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._spin)
        self.thread.start()
    
    def stop(self, success: bool = True):
        self.running = False
        if self.thread:
            self.thread.join()
        sys.stdout.write('\r')
        sys.stdout.flush()
        if success:
            print_success(self.text)
        else:
            print_error(self.text)


class InteractiveDatasetProcessor:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_or_create_config()
        self._ensure_directories()
        
        self.downloaded_files: Dict[str, List[Path]] = {}
        self.processed_samples: List[Dict] = []
        self.total_duration: float = 0.0
    
    def _load_or_create_config(self) -> Dict:
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                print_warning(f"读取配置文件失败: {e}，将使用默认配置")
        
        return self._create_default_config()
    
    def _create_default_config(self) -> Dict:
        return {
            'dataset': {
                'source': 'openslr',
                'use_mirror': True,
                'mirror_url': 'http://openslr.magicdatatech.com'
            },
            'languages': [
                {
                    'code': 'en',
                    'name': '英语',
                    'samples': 350,
                    'openslr_id': 12,
                    'dataset_name': 'LibriSpeech',
                    'subsets': ['dev-clean', 'test-clean'],
                    'url_format': 'https://www.openslr.org/resources/12/{subset}.tar.gz'
                },
                {
                    'code': 'zh-CN',
                    'name': '中文',
                    'samples': 350,
                    'openslr_id': 33,
                    'dataset_name': 'AISHELL-1',
                    'subsets': ['data_aishell'],
                    'url_format': 'https://www.openslr.org/resources/33/{subset}.tar.gz'
                },
                {
                    'code': 'fr',
                    'name': '法语',
                    'samples': 350,
                    'openslr_id': 94,
                    'dataset_name': 'MLS French',
                    'subsets': ['mls_french'],
                    'url_format': 'https://www.openslr.org/resources/94/{subset}.tar.gz'
                }
            ],
            'audio': {
                'min_duration': 5,
                'max_duration': 30,
                'total_samples': 1050,
                'total_hours': 1.5,
                'sample_rate': 16000
            },
            'formats': ['wav', 'mp3', 'flac'],
            'paths': {
                'raw_audio_dir': './raw_audio',
                'download_dir': './downloads',
                'output_dir': './output',
                'cache_dir': './cache'
            },
            'ffmpeg': {
                'enabled': True,
                'codec_mp3': '-codec:a libmp3lame -qscale:a 2',
                'codec_wav': '-codec:a pcm_s16le',
                'codec_flac': '-codec:a flac -compression_level 5'
            },
            'download': {
                'max_workers': 4,
                'chunk_size': 8192,
                'resume_download': True,
                'timeout': 120
            }
        }
    
    def _save_config(self):
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
        print_success(f"配置已保存到: {self.config_path}")
    
    def _ensure_directories(self):
        paths = self.config['paths']
        for key in ['raw_audio_dir', 'download_dir', 'output_dir', 'cache_dir']:
            path = Path(paths[key])
            path.mkdir(parents=True, exist_ok=True)
        
        for lang in self.config['languages']:
            lang_dir = Path(paths['raw_audio_dir']) / lang['code']
            lang_dir.mkdir(parents=True, exist_ok=True)
    
    def _check_ffmpeg(self) -> bool:
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                    capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def welcome(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        print_header("语音数据集处理工具")
        print("\n欢迎使用增强版语音数据集处理工具！")
        print("本工具支持：")
        print("  ✅ 交互式配置参数")
        print("  ✅ 自动下载真实语音数据集")
        print("  ✅ 实时进度显示")
        print("  ✅ 错误处理和重试机制")
        print("  ✅ 多语言支持（英语、中文、法语、德语、西班牙语等）")
        print("  ✅ 多格式转换（wav、mp3、flac）")
        
        if not self._check_ffmpeg():
            print_warning("FFmpeg 未安装，MP3 格式转换可能不可用")
        
        print("\n" + "-" * 60)
    
    def show_main_menu(self) -> int:
        choices = [
            "快速开始（使用默认配置）",
            "交互式配置向导",
            "查看当前配置",
            "下载数据集",
            "处理已下载的数据",
            "生成标签文件",
            "验证结果",
            "退出"
        ]
        
        return input_choice("请选择操作：", choices, default=0)
    
    def quick_start(self):
        print_header("快速开始")
        
        print_info("将使用以下默认配置：")
        print(f"  语言: 英语、中文、法语（各 {self.config['audio']['min_duration']}-{self.config['audio']['max_duration']} 秒）")
        print(f"  每种语言样本数: {self.config['languages'][0]['samples']}")
        print(f"  音频格式: {', '.join(self.config['formats'])}")
        print(f"  时长范围: {self.config['audio']['min_duration']}-{self.config['audio']['max_duration']} 秒")
        
        if not input_yes_no("是否继续？", default=True):
            return
        
        self.full_workflow()
    
    def config_wizard(self):
        print_header("交互式配置向导")
        
        print("\n步骤 1: 选择语言")
        print_info("预设语言选项：")
        for code, info in PRESET_DATASETS.items():
            print(f"   {info.name} ({code}): {info.description}")
        
        selected_languages = []
        
        while len(selected_languages) < 3:
            print(f"\n当前已选择: {[l['name'] for l in selected_languages]}")
            
            available_choices = []
            for code, info in PRESET_DATASETS.items():
                if code not in [l['code'] for l in selected_languages]:
                    available_choices.append(f"{info.name} ({info.approx_size})")
            
            if not available_choices:
                print_warning("没有更多可用语言")
                break
            
            available_choices.append("完成选择")
            
            choice = input_choice(f"请选择第 {len(selected_languages) + 1} 种语言：", 
                                    available_choices, default=0)
            
            if choice == len(available_choices) - 1:
                if len(selected_languages) < 3:
                    print_warning(f"至少需要选择 3 种语言，当前已选择 {len(selected_languages)} 种")
                    continue
                break
            
            selected_code = list(PRESET_DATASETS.keys())[choice]
            info = PRESET_DATASETS[selected_code]
            
            samples = input_int(f"{info.name} 的样本数", 
                                default=PRESET_SAMPLES_PER_LANG,
                                min_val=100, max_val=10000)
            
            selected_languages.append({
                'code': info.code,
                'name': info.name,
                'samples': samples,
                'openslr_id': info.openslr_id,
                'dataset_name': info.dataset_name,
                'subsets': info.subsets,
                'url_format': info.url_format
            })
        
        self.config['languages'] = selected_languages
        
        print("\n步骤 2: 配置音频参数")
        
        min_duration = input_float("最小时长（秒）", 
                                     default=PRESET_MIN_DURATION,
                                     min_val=1.0, max_val=60.0)
        
        max_duration = input_float("最大时长（秒）", 
                                     default=PRESET_MAX_DURATION,
                                     min_val=min_duration, max_val=120.0)
        
        self.config['audio']['min_duration'] = min_duration
        self.config['audio']['max_duration'] = max_duration
        
        print("\n步骤 3: 选择输出格式")
        
        format_choices = [f for f in PRESET_FORMATS]
        format_choices.append("全部三种")
        
        format_choice = input_choice("请选择输出格式：", 
                                       [f"{f.upper()}" for f in format_choices], 
                                       default=3)
        
        if format_choice == 3:
            self.config['formats'] = PRESET_FORMATS
        else:
            self.config['formats'] = [PRESET_FORMATS[format_choice]]
        
        print("\n步骤 4: 确认配置")
        print_info("当前配置：")
        for lang in self.config['languages']:
            print(f"  - {lang['name']}: {lang['samples']} 样本")
        print(f"  时长范围: {self.config['audio']['min_duration']}-{self.config['audio']['max_duration']} 秒")
        print(f"  输出格式: {', '.join(self.config['formats'])}")
        
        if input_yes_no("是否保存配置？", default=True):
            self._save_config()
        
        if input_yes_no("是否立即开始处理？", default=True):
            self.full_workflow()
    
    def show_current_config(self):
        print_header("当前配置")
        
        print("\n📚 语言配置：")
        for lang in self.config['languages']:
            print(f"  - {lang['name']} ({lang['code']})")
            print(f"    数据集: {lang.get('dataset_name', 'Unknown')}")
            print(f"    样本数: {lang['samples']}")
        
        print("\n🎵 音频配置：")
        print(f"  时长范围: {self.config['audio']['min_duration']}-{self.config['audio']['max_duration']} 秒")
        print(f"  输出格式: {', '.join(self.config['formats'])}")
        print(f"  采样率: {self.config['audio']['sample_rate']} Hz")
        
        print("\n📂 路径配置：")
        paths = self.config['paths']
        for key, value in paths.items():
            print(f"  {key}: {Path(value).absolute()}")
        
        print("\n⚙️  下载配置：")
        dl_config = self.config['download']
        print(f"  并发数: {dl_config['max_workers']}")
        print(f"  断点续传: {'启用' if dl_config['resume_download'] else '禁用'}")
        
        print("\n" + "-" * 60)
    
    def download_file_with_progress(self, url: str, output_path: Path, desc: str = "") -> bool:
        if output_path.exists() and self.config['download']['resume_download']:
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
                timeout=self.config['download']['timeout']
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
                leave=True
            ) as progress_bar:
                for chunk in response.iter_content(chunk_size=self.config['download']['chunk_size']):
                    if chunk:
                        size = f.write(chunk)
                        progress_bar.update(size)
            
            return True
            
        except Exception as e:
            print_error(f"下载失败: {e}")
            return False
    
    def check_existing_downloads(self) -> Dict[str, List[Dict]]:
        print_header("检查已下载的文件")
        
        existing = {}
        download_dir = Path(self.config['paths']['download_dir'])
        
        for lang in self.config['languages']:
            lang_code = lang['code']
            lang_dir = download_dir / lang_code
            
            if not lang_dir.exists():
                continue
            
            existing[lang_code] = []
            
            for subset in lang['subsets']:
                tar_path = lang_dir / f"{subset}.tar.gz"
                if tar_path.exists():
                    size_mb = tar_path.stat().st_size / (1024 * 1024)
                    existing[lang_code].append({
                        'subset': subset,
                        'path': tar_path,
                        'size_mb': size_mb
                    })
                    print_success(f"找到 {lang['name']} - {subset}: {size_mb:.1f} MB")
        
        return existing
    
    def download_datasets(self):
        print_header("下载数据集")
        
        existing = self.check_existing_downloads()
        
        use_mirror = self.config['dataset'].get('use_mirror', True)
        mirror_url = self.config['dataset'].get('mirror_url', '')
        
        if use_mirror and mirror_url:
            print_info(f"使用国内镜像: {mirror_url}")
        
        download_dir = Path(self.config['paths']['download_dir'])
        
        for lang in self.config['languages']:
            lang_code = lang['code']
            lang_name = lang['name']
            lang_dir = download_dir / lang_code
            lang_dir.mkdir(parents=True, exist_ok=True)
            
            print(f"\n处理语言: {lang_name}")
            
            for subset in lang['subsets']:
                tar_path = lang_dir / f"{subset}.tar.gz"
                
                if lang_code in existing and any(s['subset'] == subset for s in existing[lang_code]):
                    print_success(f"  {subset} 已存在，跳过下载")
                    continue
                
                url = lang['url_format'].format(subset=subset)
                
                if use_mirror and mirror_url:
                    url = url.replace('https://www.openslr.org', mirror_url)
                
                print_info(f"  下载 {subset}...")
                print(f"  URL: {url}")
                
                if not self.download_file_with_progress(url, tar_path, f"{lang_name} - {subset}"):
                    print_error(f"下载 {subset} 失败")
                    
                    if input_yes_no("是否重试？", default=True):
                        if not self.download_file_with_progress(url, tar_path, f"{lang_name} - {subset} (重试)"):
                            print_error(f"重试失败，请检查网络连接")
                else:
                    print_success(f"{lang_name} - {subset} 下载完成")
    
    def extract_tarball_with_progress(self, tar_path: Path, extract_to: Path) -> bool:
        print(f"  解压: {tar_path.name}")
        
        try:
            with tarfile.open(tar_path, 'r:*') as tar:
                members = tar.getmembers()
                total_files = len(members)
                
                with tqdm(total=total_files, desc="解压进度", unit="文件") as pbar:
                    for member in members:
                        try:
                            tar.extract(member, path=extract_to)
                        except Exception:
                            pass
                        pbar.update(1)
            
            return True
        except Exception as e:
            print_error(f"解压失败: {e}")
            return False
    
    def find_audio_files(self, directory: Path) -> List[Path]:
        audio_files = []
        extensions = {'.wav', '.flac', '.mp3'}
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                if Path(file).suffix.lower() in extensions:
                    audio_files.append(Path(root) / file)
        
        return audio_files
    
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
        except Exception:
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
                    codec = self.config['ffmpeg'].get('codec_mp3', '')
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
                
        except Exception:
            return False
    
    def process_language(self, lang_config: Dict) -> Tuple[List[Dict], float]:
        lang_code = lang_config['code']
        lang_name = lang_config['name']
        samples_needed = lang_config['samples']
        
        print_header(f"处理语言: {lang_name}")
        
        download_dir = Path(self.config['paths']['download_dir'])
        cache_dir = Path(self.config['paths']['cache_dir'])
        output_dir = Path(self.config['paths']['raw_audio_dir']) / lang_code
        
        min_duration = self.config['audio']['min_duration']
        max_duration = self.config['audio']['max_duration']
        formats = self.config['formats']
        
        print(f"目标样本数: {samples_needed}")
        print(f"时长范围: {min_duration}-{max_duration} 秒")
        print(f"输出格式: {', '.join(formats)}")
        
        all_audio_files = []
        
        for subset in lang_config['subsets']:
            tar_path = download_dir / lang_code / f"{subset}.tar.gz"
            
            if not tar_path.exists():
                print_warning(f"未找到 {subset} 压缩包")
                continue
            
            extract_dir = cache_dir / lang_code / subset
            
            if not extract_dir.exists():
                print(f"解压 {subset}...")
                if not self.extract_tarball_with_progress(tar_path, extract_dir):
                    continue
            
            audio_files = self.find_audio_files(extract_dir)
            all_audio_files.extend(audio_files)
            print(f"  找到 {len(audio_files)} 个音频文件")
        
        print(f"\n共找到 {len(all_audio_files)} 个音频文件")
        
        if len(all_audio_files) == 0:
            print_error("没有找到音频文件！")
            return [], 0.0
        
        import random
        random.shuffle(all_audio_files)
        
        samples_per_format = samples_needed // len(formats)
        format_counts = {fmt: 0 for fmt in formats}
        format_targets = {fmt: samples_per_format for fmt in formats}
        
        remaining = samples_needed - samples_per_format * len(formats)
        for i in range(remaining):
            fmt = list(formats)[i % len(formats)]
            format_targets[fmt] += 1
        
        print(f"格式目标: {format_targets}")
        
        selected_samples = []
        total_duration = 0.0
        
        print(f"\n开始筛选音频...")
        
        with tqdm(total=samples_needed, desc="筛选进度", unit="样本") as pbar:
            for audio_path in all_audio_files:
                if len(selected_samples) >= samples_needed:
                    break
                
                duration = self.get_audio_duration(audio_path)
                
                if duration < min_duration or duration > max_duration:
                    continue
                
                available_formats = [
                    fmt for fmt in formats 
                    if format_counts[fmt] < format_targets[fmt]
                ]
                
                if not available_formats:
                    break
                
                target_format = random.choice(available_formats) if len(available_formats) > 1 else available_formats[0]
                
                try:
                    if audio_path.suffix.lower() in ['.flac', '.wav']:
                        data, sr = sf.read(audio_path)
                        if len(data.shape) > 1:
                            data = data[:, 0]
                    else:
                        continue
                    
                    import uuid
                    audio_id = f"{lang_code}_{uuid.uuid4().hex[:8]}"
                    output_filename = f"{audio_id}.{target_format}"
                    output_path = output_dir / output_filename
                    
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
                        pbar.update(1)
                        
                except Exception:
                    continue
        
        print(f"\n{'='*60}")
        print(f"{lang_name} 处理完成")
        print(f"{'='*60}")
        print(f"成功保存: {len(selected_samples)} 个样本")
        print(f"总时长: {total_duration:.1f} 秒 = {total_duration/60:.1f} 分钟")
        print(f"格式分布: {format_counts}")
        
        return selected_samples, total_duration
    
    def process_all(self):
        print_header("处理所有数据")
        
        self.processed_samples = []
        self.total_duration = 0.0
        
        for lang_config in self.config['languages']:
            samples, duration = self.process_language(lang_config)
            self.processed_samples.extend(samples)
            self.total_duration += duration
            
            if len(samples) < lang_config['samples']:
                print_warning(f"{lang_config['name']} 只处理了 {len(samples)} 个样本, "
                             f"目标是 {lang_config['samples']} 个")
        
        print("\n" + "=" * 60)
        print("全部处理完成!")
        print("=" * 60)
        print(f"总样本数: {len(self.processed_samples)}")
        print(f"总时长: {self.total_duration:.1f} 秒 = {self.total_duration/3600:.2f} 小时")
        
        if len(self.processed_samples) >= self.config['audio']['total_samples']:
            print_success(f"样本数满足要求 (≥ {self.config['audio']['total_samples']})")
        else:
            print_warning(f"样本数不足 (当前: {len(self.processed_samples)}, "
                         f"需要: {self.config['audio']['total_samples']})")
        
        if self.total_duration >= self.config['audio']['total_hours'] * 3600:
            print_success(f"总时长满足要求 (≥ {self.config['audio']['total_hours']} 小时)")
        else:
            print_warning(f"总时长不足 (当前: {self.total_duration/3600:.2f} 小时, "
                         f"需要: {self.config['audio']['total_hours']} 小时)")
    
    def generate_labels(self):
        if not self.processed_samples:
            print_warning("没有已处理的样本，无法生成标签")
            if not input_yes_no("是否从 raw_audio 目录扫描现有文件？", default=True):
                return
            self._scan_existing_files()
        
        print_header("生成标签文件")
        
        output_dir = Path(self.config['paths']['output_dir'])
        labels_path = output_dir / "lang_labels.csv"
        
        print(f"生成标签文件: {labels_path}")
        
        with open(labels_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['audio_id', 'lang'])
            
            for sample in self.processed_samples:
                writer.writerow([sample['audio_id'], sample['lang']])
        
        print_success(f"共写入 {len(self.processed_samples)} 条标签记录")
        
        self._generate_statistics()
    
    def _scan_existing_files(self):
        print("扫描现有音频文件...")
        
        raw_audio_dir = Path(self.config['paths']['raw_audio_dir'])
        self.processed_samples = []
        self.total_duration = 0.0
        
        for lang_config in self.config['languages']:
            lang_code = lang_config['code']
            lang_dir = raw_audio_dir / lang_code
            
            if not lang_dir.exists():
                continue
            
            for f in lang_dir.iterdir():
                if f.is_file() and f.suffix.lower() in ['.wav', '.mp3', '.flac']:
                    duration = self.get_audio_duration(f)
                    self.processed_samples.append({
                        'audio_id': f.stem,
                        'lang': lang_code,
                        'lang_name': lang_config['name'],
                        'file_path': f,
                        'format': f.suffix.lower().lstrip('.'),
                        'duration': duration
                    })
                    self.total_duration += duration
        
        print_success(f"找到 {len(self.processed_samples)} 个现有文件")
    
    def _generate_statistics(self):
        output_dir = Path(self.config['paths']['output_dir'])
        stats_path = output_dir / "statistics.txt"
        
        from collections import defaultdict
        lang_stats = defaultdict(lambda: {'count': 0, 'duration': 0, 'formats': defaultdict(lambda: {'count': 0, 'duration': 0})})
        
        for sample in self.processed_samples:
            lang = sample['lang']
            fmt = sample['format']
            lang_stats[lang]['count'] += 1
            lang_stats[lang]['duration'] += sample['duration']
            lang_stats[lang]['formats'][fmt]['count'] += 1
            lang_stats[lang]['formats'][fmt]['duration'] += sample['duration']
        
        with open(stats_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("语音数据集统计信息\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"总样本数: {len(self.processed_samples)}\n")
            f.write(f"总时长: {self.total_duration:.1f} 秒 = {self.total_duration/3600:.2f} 小时\n")
            f.write(f"时长范围: {self.config['audio']['min_duration']}-{self.config['audio']['max_duration']} 秒\n\n")
            
            f.write("各语言统计:\n")
            for lang in self.config['languages']:
                code = lang['code']
                name = lang['name']
                stats = lang_stats[code]
                f.write(f"\n  {name} ({code}):\n")
                f.write(f"    样本数: {stats['count']}\n")
                f.write(f"    总时长: {stats['duration']:.1f} 秒\n")
                f.write(f"    格式分布:\n")
                for fmt, fmt_stats in stats['formats'].items():
                    f.write(f"      {fmt}: {fmt_stats['count']} 个文件, {fmt_stats['duration']:.1f} 秒\n")
        
        print_success(f"统计信息已保存到: {stats_path}")
    
    def verify_results(self):
        print_header("验证结果")
        
        raw_audio_dir = Path(self.config['paths']['raw_audio_dir'])
        output_dir = Path(self.config['paths']['output_dir'])
        labels_path = output_dir / "lang_labels.csv"
        
        if not raw_audio_dir.exists():
            print_error(f"原始音频目录不存在: {raw_audio_dir}")
            return
        
        if not labels_path.exists():
            print_error(f"标签文件不存在: {labels_path}")
            return
        
        print(f"原始音频目录: {raw_audio_dir}")
        print(f"标签文件: {labels_path}")
        
        from collections import defaultdict
        audio_files = defaultdict(list)
        formats = defaultdict(int)
        
        for lang_dir in raw_audio_dir.iterdir():
            if lang_dir.is_dir():
                lang = lang_dir.name
                for f in lang_dir.iterdir():
                    if f.is_file() and f.suffix.lower() in ['.mp3', '.wav', '.flac']:
                        audio_files[lang].append(f)
                        formats[f.suffix.lower().lstrip('.')] += 1
        
        print("\n音频文件统计:")
        total_audio = 0
        for lang, files in audio_files.items():
            lang_name = next((l['name'] for l in self.config['languages'] if l['code'] == lang), lang)
            print(f"  {lang_name} ({lang}): {len(files)} 个文件")
            total_audio += len(files)
        
        print(f"\n  总计: {total_audio} 个音频文件")
        print(f"  格式分布:")
        for fmt, count in formats.items():
            print(f"    {fmt}: {count} 个")
        
        print("\n验证标签文件...")
        labels = {}
        with open(labels_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)
            
            for row in reader:
                if len(row) >= 2:
                    audio_id, lang = row[0], row[1]
                    labels[audio_id] = lang
        
        print(f"  标签记录数: {len(labels)}")
        
        errors = []
        
        all_audio_ids = set()
        for lang, files in audio_files.items():
            for f in files:
                audio_id = f.stem
                all_audio_ids.add(audio_id)
                
                if audio_id not in labels:
                    errors.append(f"音频文件 {f.name} 没有对应的标签")
                elif labels[audio_id] != lang:
                    errors.append(f"音频文件 {f.name} 标签语言不匹配 (标签: {labels[audio_id]}, 目录: {lang})")
        
        for audio_id, lang in labels.items():
            found = False
            for ext in ['.mp3', '.wav', '.flac']:
                f = raw_audio_dir / lang / f"{audio_id}{ext}"
                if f.exists():
                    found = True
                    break
            
            if not found:
                errors.append(f"标签中的音频 {audio_id} (语言: {lang}) 没有找到对应的音频文件")
        
        print("\n" + "=" * 60)
        if total_audio >= self.config['audio']['total_samples']:
            print_success(f"样本数满足要求 (≥ {self.config['audio']['total_samples']})")
        else:
            print_error(f"样本数不足 (当前: {total_audio}, 需要: ≥ {self.config['audio']['total_samples']})")
        
        if len(audio_files) >= 3:
            print_success(f"语言种类满足要求 (≥ 3)")
        else:
            print_error(f"语言种类不足 (当前: {len(audio_files)}, 需要: ≥ 3)")
        
        if len(formats) >= 3:
            print_success(f"音频格式满足要求 (≥ 3)")
        else:
            print_error(f"音频格式不足 (当前: {len(formats)}, 需要: ≥ 3)")
        
        if errors:
            print_warning(f"发现 {len(errors)} 个问题:")
            for error in errors[:10]:
                print(f"  - {error}")
            if len(errors) > 10:
                print(f"  ... 还有 {len(errors) - 10} 个问题")
        else:
            print_success("没有发现问题！")
        
        print("=" * 60)
    
    def full_workflow(self):
        print_header("完整工作流")
        
        steps = [
            ("检查已下载的文件", self.check_existing_downloads),
            ("下载缺失的数据集", self.download_datasets),
            ("处理所有数据", self.process_all),
            ("生成标签文件", self.generate_labels),
            ("验证结果", self.verify_results)
        ]
        
        for i, (step_name, step_func) in enumerate(steps, 1):
            print(f"\n{'='*60}")
            print(f"步骤 {i}/{len(steps)}: {step_name}")
            print(f"{'='*60}")
            
            try:
                if step_name == "检查已下载的文件":
                    step_func()
                elif step_name == "下载缺失的数据集":
                    if input_yes_no("是否下载缺失的数据集？", default=True):
                        step_func()
                elif step_name == "处理所有数据":
                    if input_yes_no("是否开始处理数据？", default=True):
                        step_func()
                elif step_name == "生成标签文件":
                    if self.processed_samples:
                        step_func()
                elif step_name == "验证结果":
                    step_func()
                    
            except KeyboardInterrupt:
                print_warning("用户中断操作")
                break
            except Exception as e:
                print_error(f"步骤失败: {e}")
                if not input_yes_no("是否继续下一个步骤？", default=False):
                    break
        
        print("\n" + "=" * 60)
        print("工作流完成！")
        print("=" * 60)
        print(f"\n原始音频目录: {Path(self.config['paths']['raw_audio_dir']).absolute()}")
        print(f"标签文件: {Path(self.config['paths']['output_dir']) / 'lang_labels.csv'}")
        print(f"统计信息: {Path(self.config['paths']['output_dir']) / 'statistics.txt'}")
    
    def run(self):
        self.welcome()
        
        while True:
            try:
                choice = self.show_main_menu()
                
                if choice == 0:
                    self.quick_start()
                elif choice == 1:
                    self.config_wizard()
                elif choice == 2:
                    self.show_current_config()
                elif choice == 3:
                    self.download_datasets()
                elif choice == 4:
                    self.process_all()
                elif choice == 5:
                    self.generate_labels()
                elif choice == 6:
                    self.verify_results()
                elif choice == 7:
                    print("\n感谢使用！再见！")
                    break
                
                if choice != 7:
                    input("\n按回车键继续...")
                    
            except KeyboardInterrupt:
                print("\n\n用户中断操作")
                if input_yes_no("是否退出程序？", default=True):
                    print("再见！")
                    break
            except Exception as e:
                print_error(f"发生错误: {e}")
                import traceback
                traceback.print_exc()


def main():
    processor = InteractiveDatasetProcessor()
    processor.run()


if __name__ == "__main__":
    main()
