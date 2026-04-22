#!/usr/bin/env python3
"""
快速验证脚本 - 用于验证数据集处理结果
"""

import os
import sys
import csv
from pathlib import Path
from collections import defaultdict


def verify_results():
    base_dir = Path(__file__).parent
    raw_audio_dir = base_dir / "raw_audio"
    output_dir = base_dir / "output"
    
    labels_file = output_dir / "lang_labels.csv"
    
    print("=" * 60)
    print("验证处理结果")
    print("=" * 60)
    
    if not raw_audio_dir.exists():
        print(f"\n错误: 原始音频目录不存在: {raw_audio_dir}")
        return False
    
    if not labels_file.exists():
        print(f"\n错误: 标签文件不存在: {labels_file}")
        return False
    
    print(f"\n原始音频目录: {raw_audio_dir}")
    print(f"标签文件: {labels_file}")
    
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
        print(f"  {lang}: {len(files)} 个文件")
        total_audio += len(files)
    
    print(f"\n  总计: {total_audio} 个音频文件")
    print(f"  格式分布:")
    for fmt, count in formats.items():
        print(f"    {fmt}: {count} 个")
    
    print("\n验证标签文件...")
    labels = {}
    with open(labels_file, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        if header != ['audio_id', 'lang']:
            print(f"警告: 标签文件头格式不正确: {header}")
        
        for row in reader:
            if len(row) >= 2:
                audio_id, lang = row[0], row[1]
                labels[audio_id] = lang
    
    print(f"  标签记录数: {len(labels)}")
    
    all_audio_ids = set()
    for lang, files in audio_files.items():
        for f in files:
            audio_id = f.stem
            all_audio_ids.add(audio_id)
            
            if audio_id not in labels:
                print(f"警告: 音频文件 {f.name} 没有对应的标签")
            elif labels[audio_id] != lang:
                print(f"警告: 音频文件 {f.name} 标签语言不匹配 (标签: {labels[audio_id]}, 目录: {lang})")
    
    for audio_id, lang in labels.items():
        found = False
        for ext in ['.mp3', '.wav', '.flac']:
            f = raw_audio_dir / lang / f"{audio_id}{ext}"
            if f.exists():
                found = True
                break
        
        if not found:
            print(f"警告: 标签中的音频 {audio_id} (语言: {lang}) 没有找到对应的音频文件")
    
    print("\n" + "=" * 60)
    if total_audio >= 1000:
        print("✓ 样本数满足要求 (≥ 1000)")
    else:
        print(f"✗ 样本数不足 (当前: {total_audio}, 需要: ≥ 1000)")
    
    if len(audio_files) >= 3:
        print("✓ 语言种类满足要求 (≥ 3)")
    else:
        print(f"✗ 语言种类不足 (当前: {len(audio_files)}, 需要: ≥ 3)")
    
    if len(formats) >= 3:
        print("✓ 音频格式满足要求 (≥ 3)")
    else:
        print(f"✗ 音频格式不足 (当前: {len(formats)}, 需要: ≥ 3)")
    
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    verify_results()
