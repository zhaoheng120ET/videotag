#!/usr/bin/env python3
"""
改进版VideoTag - 支持Excel输出和视频文件夹存储
"""

import pandas as pd
import json
import subprocess
import os
import tempfile
from pathlib import Path
from datetime import datetime
import shutil
import signal
import sys

# 配置：输出到视频文件夹
def get_output_base(video_dir):
    """生成输出文件基础路径（在视频文件夹中）"""
    date_str = datetime.now().strftime("%Y%m%d")
    return os.path.join(video_dir, f"videotags_{date_str}")

def save_results_immediately(results, video_dir, format_type='all'):
    """立即保存结果到视频文件夹中的文件"""
    try:
        output_base = get_output_base(video_dir)
        
        if format_type in ['md', 'all']:
            md_file = f"{output_base}.md"
            export_markdown(results, md_file)
        
        if format_type in ['json', 'all']:
            json_file = f"{output_base}.json"
            export_json(results, json_file)
            
        if format_type in ['excel', 'all']:
            excel_file = f"{output_base}.xlsx"
            export_excel(results, excel_file)
            
        if format_type in ['csv', 'all']:
            csv_file = f"{output_base}.csv"
            export_csv(results, csv_file)
            
        print(f"💾 结果已保存到: {output_base}.*")
        
    except Exception as e:
        print(f"警告: 保存结果失败: {e}")

def export_excel(results, output_file):
    """导出为Excel格式"""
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

def export_json(results, output_file):
    """导出为JSON格式"""
    data = {
        'generated_at': datetime.now().isoformat(),
        'total_videos': len(results),
        'videos': results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# 示例使用
if __name__ == "__main__":
    # 示例数据
    sample_results = [
        {
            'video_name': 'C0411.MP4',
            'duration_formatted': '0:35',
            'frame_count': 2,
            'tags': ['螺丝刀', '电钻', '实木地板', '地板铺设']
        },
        {
            'video_name': 'C0412.MP4', 
            'duration_formatted': '0:53',
            'frame_count': 2,
            'tags': ['密封胶枪', '锤子', '实木地板', '地板铺设']
        }
    ]
    
    # 保存到视频文件夹
    video_dir = "/Volumes/Untitled/videotag"
    save_results_immediately(sample_results, video_dir, 'all')
    
    print("✅ 改进版脚本已准备好！")