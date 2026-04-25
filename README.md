# ComfyUI 批量图片生成工具

## 📁 文件说明

- `batch_generate.py` - 功能完整版，支持交互式和命令行模式
- `batch_simple.py` - 简化版，直接修改配置即可运行

## 🚀 快速开始

### 第一步：导出工作流

1. 在打开的 ComfyUI 中，确认你的工作流能正常生成图片
2. 点击右上角菜单（三个点）
3. 选择 **"Save (API Format)"**（保存 API 格式）
4. 将文件保存到 `E:\comfyui_batch_generate\workflow_api.json`

### 第二步：运行脚本

#### 方式一：简化版（推荐）

直接编辑 `batch_simple.py` 文件，修改以下配置：

```python
# 生成数量
NUM_IMAGES = 20  # 改成你想生成的数量

# 起始种子（None 表示随机）
START_SEED = None

# 文件名前缀
FILE_PREFIX = "my_batch"
```

然后运行：
```bash
python batch_simple.py
```

#### 方式二：完整版（交互式）

```bash
python batch_generate.py
```

按提示选择操作即可。

#### 方式三：命令行快速模式

```bash
# 生成 20 张，随机种子
python batch_generate.py 20

# 生成 20 张，从种子 12345 开始
python batch_generate.py 20 12345

# 生成 20 张，种子 12345，前缀 my_batch
python batch_generate.py 20 12345 my_batch
```

## 📂 输出目录

生成的图片会自动保存到：
```
E:\comfyui_batch_generate\generated_images_temp\
```

## ⚙️ 配置说明

### 完整版配置 (`batch_generate.py`)

在文件开头修改：

```python
# ComfyUI 服务器地址
SERVER_ADDRESS = "127.0.0.1:8188"  # 如果 ComfyUI 在其他端口，修改这里

# 输出目录
OUTPUT_DIR = r"E:\comfyui_batch_generate\generated_images_temp"

# 工作流文件路径
WORKFLOW_FILE = r"E:\comfyui_batch_generate\workflow_api.json"
```

### 简化版配置 (`batch_simple.py`)

在文件开头修改：

```python
# 生成数量
NUM_IMAGES = 10

# 起始种子
START_SEMAGES = None

# 文件名前缀
FILE_PREFIX = "batch"

# 服务器地址
COMFYUI_SERVER = "127.0.0.1:8188"
```

## 🔧 常见问题

### Q: 提示 "找不到工作流文件"
**A:** 确保你从 ComfyUI 导出了 API 格式的工作流（不是普通保存的 workflow 文件）。导出方式：右上角菜单 → Save (API Format)。

### Q: 连接失败
**A:** 
1. 确保 ComfyUI 已经启动并运行在默认端口 8188
2. 如果修改过端口，请修改脚本中的 `SERVER_ADDRESS` 或 `COMFYUI_SERVER`

### Q: 生成的图片位置不对
**A:** 工作流中的 Save Image 节点会影响图片保存位置。脚本会自动从 ComfyUI 的输出目录获取图片并保存到指定文件夹。

### Q: 种子如何设置
**A:** 
- `None` 或留空 = 随机种子
- 设置数字 = 从该数字开始，每张图片种子+1

## 📝 示例工作流

一个简单的工作流应该包含：
1. Load Checkpoint（加载模型）
2. CLIP Text Encode（正向提示词）
3. CLIP Text Encode（负向提示词）
4. KSampler（采样器 - 种子设置在这里）
5. VAE Decode
6. Save Image（保存图片）

确保 KSampler 节点有 `seed` 或 `noise_seed` 输入，这样脚本才能自动修改种子。

## 📞 需要帮助？

如果 ComfyUI 运行在非标准位置或需要身份验证，请修改脚本中的服务器地址配置。
