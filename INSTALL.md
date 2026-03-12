# 安装指南

## OpenClaw 技能安装

### 方法一：通过 ClawHub 安装（推荐）
```bash
npx clawhub install videotag
```

### 方法二：手动安装
```bash
# 克隆仓库
git clone https://github.com/yourusername/videotag.git
cd videotag

# 安装依赖
pip install -r requirements.txt

# 安装到 OpenClaw
cp -r . ~/.openclaw/workspace/videotag
```

## 依赖安装

### 系统依赖
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
choco install ffmpeg
```

### Python依赖
```bash
pip install -r requirements.txt
```

## API密钥配置（可选）

如需使用真正的AI分析，需要配置API密钥：

```bash
# NVIDIA API
export NVIDIA_API_KEY=your_nvidia_api_key

# 或在脚本中设置
import os
os.environ['NVIDIA_API_KEY'] = 'your_nvidia_api_key'
```

## 验证安装

```bash
# 测试脚本
python3 scripts/extract_and_tag.py --help

# 测试单个视频
python3 scripts/extract_and_tag.py /path/to/video.mp4 --format excel
```

## 故障排除

### 常见问题
1. **ffmpeg未找到**: 安装ffmpeg并确保在PATH中
2. **Python包缺失**: 运行 `pip install -r requirements.txt`
3. **API调用失败**: 检查API密钥或使用备用模式

### 获取帮助
- 查看 [SKILL.md](SKILL.md) 详细文档
- 提交 [Issue](https://github.com/yourusername/videotag/issues)
- 加入 OpenClaw 社区讨论