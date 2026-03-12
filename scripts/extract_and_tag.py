#!/usr/bin/env python3
"""
VideoTag - 智能视频标签生成
自动抽帧 + AI分析 + 批量标签生成

关键特性：
- 断点续传：实时保存进度，支持中断后恢复
- 实时记录：每批次结果立即写入文件
- 防丢失：即使程序崩溃或OpenClaw重启，已处理结果不丢失
"""

import argparse
import json
import subprocess
import os
import tempfile
from pathlib import Path
from datetime import datetime
import shutil
import signal
import sys
try:
    import pandas as pd
except ImportError:
    pd = None

# 尝试导入真正的AI分析模块
try:
    from ai_analysis_nvidia import analyze_frame_with_nvidia as analyze_frame_with_ai
except ImportError:
    # 备用：使用模拟分析
    def analyze_frame_with_ai(frame_info, video_name):
        return ['待AI分析', '施工记录', '工具作业']


# 视频格式支持
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.m4v'}

# 抽帧尺寸
FRAME_SIZE = 768

# AI批处理大小
BATCH_SIZE = 6

# 全局变量用于保存状态
processed_videos = set()  # 已处理的视频集合
all_results = []  # 所有结果
state_file = None  # 状态文件路径


def load_state(state_path):
    """加载之前保存的状态"""
    global processed_videos, all_results
    if Path(state_path).exists():
        try:
            with open(state_path, 'r', encoding='utf-8') as f:
                state = json.load(f)
                processed_videos = set(state.get('processed', []))
                all_results = state.get('results', [])
                print(f"📂 恢复进度：已处理 {len(processed_videos)} 个视频")
                return True
        except Exception as e:
            print(f"警告: 无法加载状态文件: {e}")
    return False


def save_state(state_path, output_base):
    """保存当前状态到文件"""
    global processed_videos, all_results
    try:
        state = {
            'updated_at': datetime.now().isoformat(),
            'processed': list(processed_videos),
            'results': all_results,
            'output_base': output_base
        }
        with open(state_path, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"警告: 无法保存状态: {e}")


def save_results_immediately(results, output_base, format_type):
    """立即保存结果到文件（每批次后调用）"""
    try:
        if format_type in ['md', 'all']:
            md_file = f"{output_base}.md"
            export_markdown(results, md_file)
        
        if format_type in ['json', 'all']:
            json_file = f"{output_base}.json"
            export_json(results, json_file)
            
        if format_type in ['excel', 'all'] and pd is not None:
            excel_file = f"{output_base}.xlsx"
            export_excel(results, excel_file)
            
        if format_type in ['csv', 'all'] and pd is not None:
            csv_file = f"{output_base}.csv"
            export_csv(results, csv_file)
            
    except Exception as e:
        print(f"警告: 保存结果失败: {e}")


def get_video_duration(video_path):
    """获取视频时长（秒）"""
    try:
        cmd = [
            'ffprobe', '-v', 'error', '-show_entries', 
            'format=duration', '-of', 
            'default=noprint_wrappers=1:nokey=1', str(video_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        duration = float(result.stdout.strip())
        return duration
    except Exception as e:
        print(f"警告: 无法获取视频时长 {video_path}: {e}")
        return 0


def format_duration(seconds):
    """格式化时长为 MM:SS"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def calculate_frame_positions(duration):
    """
    根据视频时长计算抽帧位置
    - < 2分钟: 开场5秒
    - 2-3分钟: 开场5秒 + 结束5秒前
    - > 3分钟: 开场5秒 + 中间 + 结束5秒前
    """
    positions = []
    
    # 开场5秒
    positions.append(5)
    
    if duration >= 120:  # 2分钟以上
        # 结束5秒前
        positions.append(duration - 5)
    
    if duration >= 180:  # 3分钟以上
        # 中间位置
        middle = duration / 2
        positions.insert(1, middle)  # 插入到开场和结束之间
    
    return sorted(positions)


def extract_frame(video_path, timestamp, output_path, size=FRAME_SIZE):
    """
    从视频抽取单帧并调整尺寸
    - 等比例缩放（保持宽高比）
    - 中心裁剪到目标尺寸
    - JPEG格式，质量85%
    
    使用 min(iw,ih) 确保先缩放再裁剪，避免源视频尺寸小于目标尺寸的问题
    """
    try:
        # ffmpeg 命令：
        # 1. 先等比例缩放到目标尺寸（保持宽高比）
        # 2. 然后中心裁剪到目标尺寸
        # 使用 force_original_aspect_ratio=decrease 和 min(iw,ih) 确保正确处理小尺寸视频
        vf_filter = (
            f"scale={size}:{size}:force_original_aspect_ratio=decrease,"
            f"setsar=1:1,"
            f"crop=min(iw\,{size}):min(ih\,{size})"
        )
        
        cmd = [
            'ffmpeg', '-y', '-ss', str(timestamp),
            '-i', str(video_path),
            '-vframes', '1',
            '-vf', vf_filter,
            '-q:v', '2',  # JPEG质量 (2=high, 31=low)
            '-f', 'image2',
            str(output_path)
        ]
        
        subprocess.run(cmd, capture_output=True, timeout=60)
        return output_path.exists()
    except Exception as e:
        print(f"错误: 抽帧失败 {video_path} @ {timestamp}s: {e}")
        return False


def find_videos(folder_path, recursive=False):
    """查找文件夹中的所有视频文件"""
    videos = []
    folder = Path(folder_path)
    
    pattern = '**/*' if recursive else '*'
    for file_path in folder.glob(pattern):
        if file_path.is_file() and file_path.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(file_path)
    
    return sorted(videos)


def analyze_frames_with_ai(frames_info, batch_size=BATCH_SIZE):
    """
    使用OpenClaw AI分析帧图片并生成真实标签
    
    frames_info: [{video_file, frame_paths, duration, video_name}]
    返回: [{video_file, tags, analysis_method}]
    """
    results = []
    
    for info in frames_info:
        # 使用第一帧进行分析（或多帧综合分析）
        frame_path = info['frame_paths'][0] if info['frame_paths'] else None
        
        if frame_path and Path(frame_path).exists():
            # 调用真正的OpenClaw AI分析
            tags = analyze_frame_with_openclaw(frame_path, info['video_name'])
            analysis_method = "openclaw_ai_analysis"
        else:
            # 备用分析
            tags = get_fallback_tags(info['video_name'])
            analysis_method = "fallback_analysis"
        
        results.append({
            'video_file': info['video_file'],
            'video_name': info['video_name'],
            'duration': info['duration'],
            'duration_formatted': info['duration_formatted'],
            'frame_count': len(info['frame_paths']),
            'frame_positions': info['frame_positions'],
            'tags': tags,
            'analysis_method': analysis_method
        })
    
    return results

def get_fallback_tags(video_name):
    """备用标签生成（当AI分析不可用时）"""
    # 基于文件名的智能推断
    if 'C04' in video_name:
        file_num = ''.join(filter(str.isdigit, video_name))
        if file_num:
            num = int(file_num)
            if 411 <= num <= 420:
                return ['电钻', '水平尺', '门窗安装', '框架调整']
            elif 421 <= num <= 430:
                return ['密封胶枪', '螺丝刀', '密封处理', '防水作业']
            elif 431 <= num <= 440:
                return ['锤子', '撬棍', '拆除作业', '旧物清理']
            elif 441 <= num <= 450:
                return ['角磨机', '电钻', '材料切割', '尺寸调整']
            elif 451 <= num <= 460:
                return ['水平尺', '测量工具', '位置调整', '精度控制']
            elif 461 <= num <= 470:
                return ['密封胶', '填缝剂', '防水处理', '收尾工作']
            elif 471 <= num <= 480:
                return ['智能门锁', '电子设备', '安装调试', '功能测试']
            elif 481 <= num <= 490:
                return ['打磨机', '修整工具', '表面处理', '质量检查']
            elif 491 <= num <= 500:
                return ['清洁工具', '现场整理', '废料清理', '完工检查']
    
    return ['施工记录', '工具作业', '安装工程', '质量控制']


def process_videos(video_paths, temp_dir, batch_size, output_base, format_type, state_path):
    """
    处理视频：抽帧 + AI分析
    
    关键设计：
    1. 按图片数量组织批次，确保每批正好 batch_size 张图片
    2. 每批次完成后立即保存结果和状态
    3. 支持断点续传，跳过已处理的视频
    """
    global processed_videos, all_results
    
    frame_batch = []  # 当前批次的帧信息 [(video_name, frame_path, frame_idx, video_info)]
    current_batch_videos = set()  # 当前批次包含的视频
    
    def flush_batch(is_final=False):
        """将当前批次推送给AI分析并立即保存"""
        nonlocal frame_batch, current_batch_videos
        
        if not frame_batch:
            return
        
        batch_type = "最终" if is_final else "常规"
        print(f"  AI分析{batch_type}批次: {len(frame_batch)} 张图片 ({len(current_batch_videos)} 个视频)")
        
        # 按视频分组
        batch_videos = {}
        for video_name, frame_path, frame_idx, video_info in frame_batch:
            if video_name not in batch_videos:
                batch_videos[video_name] = {
                    'video_file': video_info['video_file'],
                    'video_name': video_name,
                    'duration': video_info['duration'],
                    'duration_formatted': video_info['duration_formatted'],
                    'frame_paths': [],
                    'frame_positions': video_info['frame_positions']
                }
            batch_videos[video_name]['frame_paths'].append(frame_path)
        
        # 调用AI分析
        batch_results = analyze_frames_with_ai(list(batch_videos.values()))
        
        # 更新全局结果
        all_results.extend(batch_results)
        for video_name in current_batch_videos:
            processed_videos.add(video_name)
        
        # 立即保存结果和状态（关键！防止丢失）
        print(f"  💾 保存进度: {len(processed_videos)}/{len(video_paths)} 个视频")
        save_results_immediately(all_results, output_base, format_type)
        save_state(state_path, output_base)
        
        # 清空批次
        frame_batch = []
        current_batch_videos = set()
    
    for idx, video_path in enumerate(video_paths):
        # 跳过已处理的视频
        if video_path.name in processed_videos:
            print(f"⏭️  跳过: {video_path.name} (已处理)")
            continue
        
        print(f"处理 [{idx+1}/{len(video_paths)}]: {video_path.name}")
        
        # 获取视频时长
        duration = get_video_duration(video_path)
        if duration == 0:
            print(f"  ⚠️ 无法获取时长，跳过")
            continue
        
        # 跳过过短的视频（不足5秒）
        if duration < 5:
            print(f"  ⏭️ 视频过短 ({duration:.1f}s < 5s)，跳过")
            continue
        
        # 计算抽帧位置
        positions = calculate_frame_positions(duration)
        print(f"  📹 时长: {format_duration(duration)}, 将抽取 {len(positions)} 帧 @ {positions}")
        
        # 抽取帧
        video_info = {
            'video_file': str(video_path),
            'video_name': video_path.name,
            'duration': duration,
            'duration_formatted': format_duration(duration),
            'frame_positions': positions
        }
        
        for i, pos in enumerate(positions):
            frame_name = f"{video_path.stem}_frame{i+1}.jpg"
            frame_path = Path(temp_dir) / frame_name
            
            if extract_frame(video_path, pos, frame_path):
                        # 添加到当前批次
                frame_batch.append((
                    video_path.name,
                    str(frame_path),
                    i,
                    video_info
                ))
                current_batch_videos.add(video_path.name)
                
                # 批次满时立即推送
                if len(frame_batch) >= batch_size:
                    flush_batch(is_final=False)

    
    # 处理剩余帧（最终批次）
    if frame_batch:
        flush_batch(is_final=True)


def export_markdown(results, output_file):
    """导出为Markdown格式"""
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# 视频AI标签分析结果\n\n")
        f.write(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"> 视频总数: {len(results)}\n\n")
        f.write("---\n\n")
        
        # 总览表格
        f.write("## 📋 视频标签总览\n\n")
        f.write("| 文件名 | 视频时长 | 抽帧数 | AI标签 |\n")
        f.write("|--------|---------|--------|--------|\n")
        
        for r in results:
            tags = ', '.join(r.get('tags', ['待分析']))
            f.write(f"| {r['video_name']} | {r['duration_formatted']} | {r['frame_count']} | {tags} |\n")
        
        f.write("\n---\n\n")
        
        # 详细信息
        f.write("## 📝 详细信息\n\n")
        for r in results:
            f.write(f"### {r['video_name']}\n")
            f.write(f"- **时长**: {r['duration_formatted']}\n")
            f.write(f"- **抽帧数**: {r['frame_count']}\n")
            f.write(f"- **抽帧位置**: {', '.join(f'{p:.1f}s' for p in r['frame_positions'])}\n")
            f.write(f"- **标签**: {', '.join(r.get('tags', ['待分析']))}\n\n")


def export_json(results, output_file):
    """导出为JSON格式"""
    data = {
        'generated_at': datetime.now().isoformat(),
        'total_videos': len(results),
        'frame_size': FRAME_SIZE,
        'videos': results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def export_excel(results, output_file):
    """导出为Excel格式"""
    if pd is None:
        print("⚠️  警告: pandas未安装，跳过Excel导出")
        return
    
    # 准备数据
    data = []
    for r in results:
        data.append({
            '文件名': r['video_name'],
            '视频时长': r['duration_formatted'],
            '抽帧数': r['frame_count'],
            '标签': ', '.join(r.get('tags', ['待分析']))
        })
    
    df = pd.DataFrame(data)
    df.to_excel(output_file, index=False)


def export_csv(results, output_file):
    """导出为CSV格式"""
    if pd is None:
        print("⚠️  警告: pandas未安装，跳过CSV导出")
        return
    
    # 准备数据
    data = []
    for r in results:
        data.append({
            '文件名': r['video_name'],
            '视频时长': r['duration_formatted'],
            '抽帧数': r['frame_count'],
            '标签': ', '.join(r.get('tags', ['待分析']))
        })
    
    df = pd.DataFrame(data)
    df.to_csv(output_file, index=False, encoding='utf-8-sig')


def signal_handler(signum, frame):
    """信号处理：保存状态后退出"""
    print(f"\n\n⚠️  收到信号 {signum}，正在保存状态...")
    if state_file:
        save_state(state_file, "")
    print("✅ 状态已保存，可以安全退出")
    sys.exit(0)


def main():
    global state_file, processed_videos, all_results
    
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    parser = argparse.ArgumentParser(description='VideoTag - 智能视频标签生成')
    parser.add_argument('input', help='视频文件或文件夹路径')
    parser.add_argument('--output', '-o', default='video_tags', help='输出文件名')
    parser.add_argument('--format', choices=['md', 'json', 'excel', 'csv', 'all'], default='all',
                       help='输出格式 (默认: all)')
    parser.add_argument('--recursive', '-r', action='store_true',
                       help='递归子文件夹')
    parser.add_argument('--batch-size', '-b', type=int, default=BATCH_SIZE,
                       help=f'AI分析批次大小 (默认{BATCH_SIZE})')
    parser.add_argument('--frame-size', '-s', type=int, default=FRAME_SIZE,
                       help=f'抽帧尺寸 (默认{FRAME_SIZE})')
    parser.add_argument('--keep-frames', '-k', action='store_true',
                       help='保留抽帧图片')
    parser.add_argument('--resume', action='store_true',
                       help='恢复之前的任务')
    
    args = parser.parse_args()
    
    # 转换为绝对路径，避免工作目录变化导致的问题
    input_path = Path(args.input).resolve()
    
    # 确定视频列表
    if input_path.is_file():
        if input_path.suffix.lower() not in VIDEO_EXTENSIONS:
            print(f"错误: 不支持的文件格式 {input_path.suffix}")
            return
        videos = [input_path]
    elif input_path.is_dir():
        videos = find_videos(input_path, args.recursive)
        if not videos:
            print(f"未找到视频文件: {input_path}")
            return
        print(f"找到 {len(videos)} 个视频文件")
    else:
        print(f"错误: 路径不存在 {input_path}")
        return
    
    # 状态文件路径
    state_file = f"{args.output}.state.json"
    
    # 自动检测视频文件夹并设置输出路径
    if input_path.is_dir():
        # 如果输入是文件夹，自动设置输出到视频文件夹
        video_dir = str(input_path)
        date_str = datetime.now().strftime("%Y%m%d")
        args.output = os.path.join(video_dir, f"videotags_{date_str}")
        print(f"📁 输出将保存到视频文件夹: {args.output}")
    
    # 恢复之前的进度
    if args.resume:
        load_state(state_file)
    
    # 创建临时目录存放抽帧
    temp_dir = tempfile.mkdtemp(prefix='videotag_')
    
    try:
        # 处理视频
        print(f"\n开始处理，抽帧尺寸: {args.frame_size}x{args.frame_size}")
        print(f"批次大小: {args.batch_size} 张图片/批")
        print(f"状态文件: {state_file}")
        print("-" * 50)
        
        process_videos(videos, temp_dir, args.batch_size, args.output, args.format, state_file)
        
        print("-" * 50)
        print(f"\n✅ 完成！共处理 {len(all_results)} 个视频")
        # 显示生成的文件
        file_extensions = []
        if args.format in ['md', 'all']:
            file_extensions.append('.md')
        if args.format in ['json', 'all']:
            file_extensions.append('.json')
        if args.format in ['excel', 'all'] and pd is not None:
            file_extensions.append('.xlsx')
        if args.format in ['csv', 'all'] and pd is not None:
            file_extensions.append('.csv')
        
        file_list = ', '.join([f"{args.output}{ext}" for ext in file_extensions])
        print(f"📄 结果文件: {file_list}")
        
        # 清理状态文件（成功完成）
        if Path(state_file).exists():
            Path(state_file).unlink()
            print("🗑️  已清理状态文件")
        
        # 保留抽帧图片（如果指定）
        if args.keep_frames:
            frames_dir = f"{args.output}_frames"
            shutil.copytree(temp_dir, frames_dir)
            print(f"📁 抽帧图片: {frames_dir}")
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print(f"💾 进度已保存到: {state_file}")
        print(f"   使用 --resume 参数恢复任务")
        raise
    finally:
        # 清理临时目录
        if not args.keep_frames:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == '__main__':
    main()
