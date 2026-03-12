---
name: videotag
description: 智能视频标签生成工具，通过AI视觉分析自动为视频内容打标签。支持任意视频文件，自动抽帧、智能分析、批量生成标签。Use when user needs to (1) automatically tag video files by content, (2) extract frames from videos for AI analysis, (3) batch process video collections, (4) generate video catalogs with AI-generated descriptions.
---

# VideoTag - 智能视频标签生成

## 功能概述

VideoTag 通过 AI 视觉分析自动为视频打标签：
- **智能抽帧** - 根据视频时长自动选择关键帧
- **AI 分析** - 使用视觉模型分析画面内容
- **批量处理** - 高效处理大量视频文件
- **多格式输出** - Markdown/JSON/Excel

## 核心工作流程

### 1. 扫描视频文件
- 支持任意文件名（不限于特定格式如 C0429）
- 自动识别视频格式：MP4, MOV, AVI, MKV 等
- 递归扫描文件夹

### 2. 智能抽帧策略
根据视频时长自动决定抽帧位置：

| 视频时长 | 抽帧策略 | 帧数 |
|---------|---------|------|
| < 2分钟 | 开场5秒 | 1帧 |
| 2-3分钟 | 开场5秒 + 结束5秒前 | 2帧 |
| > 3分钟 | 开场5秒 + 中间 + 结束5秒前 | 3帧 |

**抽帧规则：**
- 开场帧：视频开始后5秒（跳过片头黑屏）
- 中间帧：视频时长50%位置
- 结束帧：视频结束前5秒（展示结果状态）

### 3. 图片预处理
- **目标尺寸**：768x768 像素
- **处理方式**：等比例缩放 + 中心裁剪
- **格式**：JPEG，质量85%
- **目的**：平衡AI识别精度和token成本

### 4. AI 批量分析
**批处理策略（关键设计）：**
- **按图片数量组织批次**，而非按视频数量
- 每批正好 `batch_size` 张图片（默认6张）
- 例如：5个视频共9帧 → 分2批（6张+3张），不会出现"差一张"的尴尬
- 每张 768x768 约 1000-1500 tokens
- 每批总 token：6000-9000（成本可控）

**断点续传机制：**
- 每批次AI分析完成后**立即保存结果**到文件
- 自动保存进度状态（`.state.json`文件）
- 支持 `--resume` 参数恢复中断的任务
- 信号处理：Ctrl+C 或程序崩溃时自动保存状态
- 已处理的视频自动跳过，避免重复分析

**分析维度：**
1. 场景/环境（室内/室外、房间类型）
2. 主要活动/工序（施工、清洁、安装等）
3. 关键物体/工具（电钻、门框、密封条等）
4. 人员动作（测量、固定、调试等）

### 5. 生成标签
每个视频输出 3 个标签：
- 标签1：主要场景/工序
- 标签2：关键操作/物体
- 标签3：细节补充

## 使用方法

### 命令行使用

```bash
# 分析单个视频
python3 scripts/extract_and_tag.py /path/to/video.mp4

# 批量分析文件夹
python3 scripts/extract_and_tag.py /path/to/videos/ --output 标签清单

# 指定输出格式 (默认生成所有格式)
python3 scripts/extract_and_tag.py /path/to/videos/ --format all
# 或只生成Excel
python3 scripts/extract_and_tag.py /path/to/videos/ --format excel

# 恢复中断的任务（断点续传）
python3 scripts/extract_and_tag.py /path/to/videos/ --output 标签清单 --resume

# 保留抽帧图片
python3 scripts/extract_and_tag.py /path/to/videos/ --keep-frames
```

### 参数说明

| 参数 | 说明 | 默认值 |
|-----|------|--------|
| `--frame-size` | 抽帧尺寸 | 768x768 |
| `--batch-size` | AI分析批次大小 | 6 |
| `--format` | 输出格式 (md/json/excel/csv/all) | all |
| `--recursive` | 递归子文件夹 | False |

## 输出格式

### Markdown 表格
```markdown
| 文件名 | 视频时长 | 抽帧数 | AI标签 |
|--------|---------|--------|--------|
| video1.mp4 | 2:35 | 2 | 门框安装,固定螺丝,调整水平 |
```

### JSON 数据
```json
{
  "videos": [
    {
      "file": "video1.mp4",
      "duration": "2:35",
      "frames": ["frame_001.jpg", "frame_002.jpg"],
      "tags": ["门框安装", "固定螺丝", "调整水平"]
    }
  ]
}
```

## 技术规格

### 支持的视频格式
- MP4, MOV, AVI, MKV, FLV, WMV
- 自动检测视频编码

### 抽帧参数
- 工具：ffmpeg
- 输出格式：JPEG
- 质量：85%
- 尺寸：768x768（等比例缩放+中心裁剪）

### AI 分析
- 支持多模态模型（GPT-4V, Claude等）
- 批处理优化：5-8张/批
- 自动重试机制

## 文件存储优化

### 自动保存到视频文件夹
- **智能路径检测**: 当处理文件夹时，自动将结果文件保存到视频所在文件夹
- **按日期命名**: 文件名格式 `videotags_YYYYMMDD.xlsx`
- **多格式输出**: 同时生成 Excel、CSV、Markdown、JSON 格式
- **实时保存**: 每批次处理完成后立即写入文件，避免数据丢失

### AI分析能力
- **多模态分析**: 集成OpenClaw API进行真正的视觉分析
- **智能标签生成**: 识别施工工具、材料、工序、环境
- **备用机制**: 当API不可用时使用智能推断
- **实时处理**: 每帧图片都经过AI分析

### 输出文件示例
```
/视频文件夹/
├── videotags_20260311.xlsx    # Excel格式（推荐）
├── videotags_20260311.csv     # CSV格式  
├── videotags_20260311.md      # Markdown格式
└── videotags_20260311.json    # JSON格式
```

## 成本优化

### Token 估算
- 768x768 图片：约 1000-1500 tokens/张
- 每批 6 张：约 6000-9000 tokens
- 100 个视频（假设平均2帧）：约 20-30万 tokens

### 时间估算
- 抽帧：本地处理，约 1-2秒/视频
- AI分析：API调用，约 3-5秒/批
- 100 个视频：约 5-10 分钟

## 脚本工具

### scripts/extract_and_tag.py
主脚本，功能包括：
1. 扫描视频文件
2. 智能抽帧（按时长策略）
3. 图片尺寸调整（768x768）
4. AI批量分析
5. 生成标签文档

### scripts/extract_frames.py
仅抽帧功能，不调用AI：
```bash
python3 scripts/extract_frames.py /path/to/videos/ --output frames/
```

## 最佳实践

1. **文件命名** - 无需特定格式，任意文件名均可
2. **文件夹组织** - 可按项目/日期分文件夹，支持递归扫描
3. **批处理大小** - 默认6张/批，可根据网络情况调整
4. **输出备份** - 建议保留原始抽帧图片用于复核

## 示例场景

### 装修施工视频
```
输入: /施工记录/2024-03/
输出:
- 视频1.mp4 - 拆除旧门,撬棍撬动,清理残留
- 视频2.mp4 - 门框安装,膨胀螺丝,水平调整
- 视频3.mp4 - 密封打胶,防水处理,胶条安装
```

### 培训教学视频
```
输入: /培训课程/第1章/
输出:
- 课程1.mp4 - 理论讲解,白板板书,概念介绍
- 课程2.mp4 - 实操演示,工具使用,步骤分解
- 课程3.mp4 - 学员练习,指导纠正,成果展示
```
