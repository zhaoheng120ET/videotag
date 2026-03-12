#!/usr/bin/env python3
"""
VideoTag - 仅抽帧功能（不调用AI）
用于批量抽取视频关键帧
"""

import argparse
import subprocess
import os
from pathlib import Path
import shutil


VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}
FRAME_SIZE = 768


def get_video_duration(video_path):
    """获取视频时长（秒）"""
    try:
        cmd = [
            'ffprobe', '-v', 'error', '-show_entries', 
            'format=duration', '-of', 
            'default=noprint_wrappers=1:nokey=1', str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return float(result.stdout.strip())
    except:
        return 0


def calculate_frame_positions(duration):
    """根据时长计算抽帧位置"""
    positions = [5]  # 开场5秒
    
    if duration >= 120:  # 2分钟以上
        positions.append(duration - 5)
    
    if duration >= 180:  # 3分钟以上
        positions.insert(1, duration / 2)
    
    return sorted(positions)


def extract_frame(video_path, timestamp, output_path, size=FRAME_SIZE):
    """抽取单帧并调整尺寸"""
    try:
        cmd = [
            'ffmpeg', '-y', '-ss', str(timestamp),
            '-i', str(video_path),
            '-vframes', '1',
            '-vf', f'scale={size}:{size}:force_original_aspect_ratio=decrease,crop={size}:{size}',
            '-q:v', '2',
            '-f', 'image2',
            str(output_path)
        ]
        subprocess.run(cmd, capture_output=True, timeout=60)
        return output_path.exists()
    except:
        return False


def find_videos(folder_path, recursive=False):
    """查找视频文件"""
    videos = []
    folder = Path(folder_path)
    pattern = '**/*' if recursive else '*'
    for file_path in folder.glob(pattern):
        if file_path.is_file() and file_path.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(file_path)
    return sorted(videos)


def main():
    parser = argparse.ArgumentParser(description='VideoTag - 视频抽帧工具')
    parser.add_argument('input', help='视频文件或文件夹路径')
    parser.add_argument('--output', '-o', required=True, help='输出文件夹')
    parser.add_argument('--recursive', '-r', action='store_true',
                       help='递归子文件夹')
    parser.add_argument('--frame-size', '-s', type=int, default=FRAME_SIZE,
                       help=f'抽帧尺寸 (默认{FRAME_SIZE})')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 确定视频列表
    if input_path.is_file():
        videos = [input_path]
    elif input_path.is_dir():
        videos = find_videos(input_path, args.recursive)
    else:
        print(f"错误: 路径不存在 {input_path}")
        return
    
    print(f"找到 {len(videos)} 个视频文件")
    print(f"抽帧尺寸: {args.frame_size}x{args.frame_size}")
    print(f"输出目录: {output_dir}\n")
    
    total_frames = 0
    for video_path in videos:
        duration = get_video_duration(video_path)
        if duration == 0:
            continue
        
        # 跳过过短的视频（不足5秒）
        if duration < 5:
            print(f"⏭️  {video_path.name} - 视频过短 ({duration:.1f}s < 5s)，跳过")
            continue
        
        positions = calculate_frame_positions(duration)
        
        # 为每个视频创建子文件夹
        video_output_dir = output_dir / video_path.stem
        video_output_dir.mkdir(exist_ok=True)
        
        for i, pos in enumerate(positions):
            frame_name = f"frame_{i+1:02d}_{pos:.1f}s.jpg"
            frame_path = video_output_dir / frame_name
            
            if extract_frame(video_path, pos, frame_path, args.frame_size):
                total_frames += 1
                print(f"✅ {video_path.name} - {frame_name}")
            else:
                print(f"❌ {video_path.name} - 抽帧失败 @ {pos:.1f}s")
    
    print(f"\n完成！共抽取 {total_frames} 帧")


if __name__ == '__main__':
    main()
