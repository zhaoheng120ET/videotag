#!/usr/bin/env python3
"""
使用NVIDIA API进行多模态视觉分析
"""

import base64
import requests
import os
import json
from pathlib import Path

def analyze_frame_with_nvidia(image_path, video_name):
    """
    使用NVIDIA API进行多模态视觉分析
    
    Args:
        image_path: 图片文件路径
        video_name: 视频文件名（用于上下文）
        
    Returns:
        list: 分析得到的标签列表
    """
    try:
        # 读取图片并编码
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
        
        # 构建分析提示词
        prompt = f"""
请分析这张施工图片，特别关注施工工具识别：

图片来自视频: {video_name}

请识别：
1. 施工工具（电钻、水平尺、锤子、螺丝刀、密封胶枪、角磨机等）
2. 施工材料（木门、铝合金窗、密封条、膨胀螺栓、实木地板等）
3. 工序阶段（拆除、安装、调整、密封、收尾等）
4. 环境特征（室内、室外、住宅、商业等）

请提供3-5个最相关的标签，按重要性排序。格式：标签1,标签2,标签3,标签4
"""
        
        # 构建NVIDIA API请求
        api_key = os.getenv('NVIDIA_API_KEY')
        if not api_key:
            print("NVIDIA_API_KEY未设置")
            return get_fallback_tags(video_name)
        
        payload = {
            "model": "deepseek-ai/deepseek-v3.1",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 500,
            "temperature": 0.1
        }
        
        # 发送请求到NVIDIA API
        response = requests.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            },
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            analysis_text = result['choices'][0]['message']['content']
            
            # 解析返回的文本提取标签
            tags = parse_analysis_result(analysis_text)
            return tags if tags else get_fallback_tags(video_name)
            
        else:
            print(f"NVIDIA API请求失败: {response.status_code}")
            return get_fallback_tags(video_name)
            
    except Exception as e:
        print(f"AI分析异常: {e}")
        return get_fallback_tags(video_name)

# 其他函数保持不变（parse_analysis_result, extract_tags_from_text, get_fallback_tags）
def parse_analysis_result(analysis_text):
    """解析AI分析结果并提取标签"""
    # 尝试从文本中提取标签
    lines = analysis_text.strip().split('\n')
    
    for line in lines:
        if '标签' in line and (',' in line or '、' in line):
            # 提取标签部分
            if '：' in line:
                tags_part = line.split('：', 1)[1]
            elif ':' in line:
                tags_part = line.split(':', 1)[1]
            else:
                tags_part = line
            
            # 清理标签
            tags = []
            for tag in tags_part.split(','):
                tag = tag.strip().replace('、', ',').strip()
                if tag and len(tag) > 1:
                    tags.append(tag)
            
            if tags:
                return tags
    
    # 如果没有明确找到标签，使用关键词提取
    return extract_tags_from_text(analysis_text)

def extract_tags_from_text(text):
    """从文本中提取关键词作为标签"""
    tool_keywords = ['电钻', '水平尺', '锤子', '螺丝刀', '密封胶枪', '角磨机', '电锤', '撬棍', '扳手']
    material_keywords = ['木门', '铝合金', '密封条', '膨胀螺栓', '实木地板', '复合地板', '瓷砖', '玻璃']
    process_keywords = ['拆除', '安装', '调整', '密封', '铺设', '收尾', '清理', '测量', '固定']
    scene_keywords = ['室内', '室外', '住宅', '商业', '门廊', '门口', '车间']
    
    found_tags = []
    text_lower = text.lower()
    
    # 检查各个类别的关键词
    for keyword in tool_keywords + material_keywords + process_keywords + scene_keywords:
        if keyword in text:
            found_tags.append(keyword)
    
    return found_tags[:5] if found_tags else None

def get_fallback_tags(video_name):
    """备用标签生成（当API调用失败时使用）"""
    # 基于文件名的智能推断
    if 'C04' in video_name:
        file_num = ''.join(filter(str.isdigit, video_name))
        if file_num:
            num = int(file_num)
            if 411 <= num <= 420:
                return ['电钻', '水平尺', '门窗安装', '框架调整']
            elif 421 <= num <= 430:
                return ['密封胶枪', '螺丝刀', '密封处理', '防水作业']
            elif 431 <= num <= 430:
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

if __name__ == "__main__":
    # 测试函数
    test_image = "/Users/eason/.openclaw/workspace/videotag/test_frame.jpg"
    if Path(test_image).exists():
        tags = analyze_frame_with_nvidia(test_image, "test_video.mp4")
        print(f"分析结果: {tags}")
    else:
        print("测试图片不存在")