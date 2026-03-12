# VideoTag - 智能视频标签生成工具

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

一个基于AI视觉分析的智能视频标签生成工具，专为OpenClaw AI助手设计。

## ✨ 功能特性

- 🎯 **智能抽帧** - 根据视频时长自动选择关键帧
- 🤖 **真正AI分析** - 使用NVIDIA多模态API进行视觉分析
- 📦 **批量处理** - 高效处理大量视频文件
- 📊 **多格式输出** - Excel/CSV/Markdown/JSON多种输出格式
- 📁 **自动保存** - 结果自动保存到视频文件夹
- 🔄 **断点续传** - 支持中断后恢复，避免重复工作
- 💾 **实时保存** - 每批次结果立即写入文件，防丢失

## 🚀 快速开始

### 安装要求

1. **系统依赖**:
   ```bash
   # 安装 ffmpeg (macOS)
   brew install ffmpeg
   
   # 安装 ffmpeg (Ubuntu/Debian)
   sudo apt install ffmpeg
   ```

2. **Python环境**: Python 3.8+
   ```bash
   pip install pandas openpyxl requests
   ```

3. **API密钥** (可选):
   ```bash
   export NVIDIA_API_KEY=your_nvidia_api_key
   ```

### 使用方法

```bash
# 处理文件夹（自动保存到视频文件夹）
python3 scripts/extract_and_tag.py /path/to/videos/ --format all

# 处理单个文件（保存到当前目录）
python3 scripts/extract_and_tag.py /path/to/video.mp4 --format excel

# 指定输出格式
python3 scripts/extract_and_tag.py /path/to/videos/ --format excel

# 恢复中断的任务
python3 scripts/extract_and_tag.py /path/to/videos/ --resume

# 保留抽帧图片
python3 scripts/extract_and_tag.py /path/to/videos/ --keep-frames
```

## 📁 项目结构

```
videotag/
├── SKILL.md              # OpenClaw技能说明文档
├── scripts/
│   ├── extract_and_tag.py    # 主脚本：抽帧+AI分析
│   ├── ai_analysis_nvidia.py # NVIDIA API分析模块
│   ├── ai_analysis.py        # OpenClaw API分析模块（备用）
│   └── generate_excel_csv.py # 辅助工具
├── requirements.txt      # Python依赖
├── LICENSE              # MIT许可证
└── README.md            # 项目说明
```

## 🎯 核心功能

### 真正的AI分析
- **多模态视觉分析**: 集成NVIDIA API进行图片内容识别
- **智能标签生成**: 自动识别施工工具、材料、工序、环境
- **备用机制**: 当API不可用时使用智能推断

### 智能文件存储
- **自动路径检测**: 处理文件夹时结果自动保存到视频所在目录
- **按日期命名**: 文件名格式 `videotags_YYYYMMDD.xlsx`
- **多格式输出**: 同时生成 Excel、CSV、Markdown、JSON

### 输出格式
- **Excel (.xlsx)**: 便于数据分析和进一步处理
- **CSV (.csv)**: 通用格式，适合各种程序读取
- **Markdown (.md)**: 便于阅读和分享
- **JSON (.json)**: 便于程序处理

## ⚙️ 技术规格

### 支持的视频格式
- MP4, MOV, AVI, MKV, FLV, WMV, M4V

### 抽帧策略
根据视频时长自动决定抽帧位置：

| 视频时长 | 抽帧策略 | 帧数 |
|---------|---------|------|
| < 2分钟 | 开场5秒 | 1帧 |
| 2-3分钟 | 开场5秒 + 结束5秒前 | 2帧 |
| > 3分钟 | 开场5秒 + 中间 + 结束5秒前 | 3帧 |

## 📊 应用场景

### 装修施工管理
```
输入: 施工记录视频
输出: 
- 视频1.mp4 - 拆除旧门,撬棍撬动,清理残留
- 视频2.mp4 - 门框安装,膨胀螺丝,水平调整  
- 视频3.mp4 - 密封打胶,防水处理,胶条安装
```

### 培训教学记录
```
输入: 培训课程视频
输出:
- 课程1.mp4 - 理论讲解,白板板书,概念介绍
- 课程2.mp4 - 实操演示,工具使用,步骤分解
- 课程3.mp4 - 学员练习,指导纠正,成果展示
```

## 🚀 发布信息

- **版本**: v1.0.0
- **发布日期**: 2026-03-11
- **功能**: 完整的视频标签生成解决方案
- **许可证**: MIT

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🙏 致谢

感谢 OpenClaw 社区的支持和反馈！