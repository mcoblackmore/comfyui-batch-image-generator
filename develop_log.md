# ComfyUI 批量图片生成工具 - 开发日志

## 项目概述
创建一个 Python 脚本工具，用于批量调用 ComfyUI API 生成图片，支持不同提示词、固定种子、自动保存最大分辨率图片等功能。

---

## 开发时间线

### 2026-04-25

#### 第一阶段：环境准备 (11:00 - 11:30)
- 分析现有 ComfyUI 安装情况
- 发现 4 个 ComfyUI 实例，占用约 216 GB 空间
- 清理旧版本，释放 60.66 GB 空间
- 确定使用 `E:\ComfyUI_windows_portable_nvidia` 版本进行开发

#### 第二阶段：需求分析 (11:30 - 12:00)
**用户需求：**
1. 批量生成图片（5张起，后续扩展到10张）
2. 每个提示词生成一张图片（不是多张不同分辨率）
3. 保存最大分辨率（4K）的图片
4. 固定种子，保证风格一致性
5. 支持白板风格手绘效果
6. 自动保存到指定目录

**技术挑战：**
- ComfyUI API 调用
- 多分辨率图片选择
- 超时保护
- 错误处理

#### 第三阶段：核心功能开发 (12:00 - 13:00)

**创建文件：**
1. `batch_generate.py` - 完整功能版，支持交互式菜单
2. `batch_simple.py` - 简化版，直接修改配置运行
3. `batch_simple_run.py` - 无emoji版本，解决编码问题
4. `batch_generator_pro.py` - 最终版本，包含所有功能

**核心功能实现：**

**1. API 通信模块**
```python
def send_prompt(workflow):
    """发送生成请求"""
    data = json.dumps({"prompt": workflow}).encode()
    req = urllib.request.Request(f"http://{SERVER_ADDRESS}/prompt", data=data)
    response = urllib.request.urlopen(req).read()
    return json.loads(response)
```

**2. 智能图片选择（关键创新）**
```python
# 找到最大的图片（通常是4K分辨率）
largest_img = None
largest_size = 0

for img_info in images:
    # 下载并比较大小
    img_data = download_image_data(img_info)
    if len(img_data) > largest_size:
        largest_size = len(img_data)
        largest_img = img_data

# 只保存最大的那张
save_image(largest_img, save_path)
```

**3. 超时保护机制**
```python
def wait_for_completion(prompt_id, timeout=300):
    """等待任务完成，带超时"""
    start_time = time.time()
    while True:
        if time.time() - start_time > timeout:
            raise TimeoutError(f"生成超时 (>{timeout}秒)")
        
        # 检查状态
        history = get_history(prompt_id)
        if prompt_id in history:
            return history[prompt_id]
        
        time.sleep(1)  # 每秒检查一次
```

**4. 工作流动态更新**
```python
def update_workflow(workflow, positive_prompt, seed):
    """动态更新工作流中的提示词和种子"""
    for node_id, node in workflow.items():
        # 更新正提示词
        if is_clip_text_encode_node(node):
            node['inputs']['text'] = positive_prompt
        
        # 更新种子
        if is_sampler_node(node):
            node['inputs']['seed'] = seed
```

#### 第四阶段：提示词设计 (13:00 - 13:30)

**创建了 10 个白板风格手绘提示词：**

1. **流程图/思维导图风格** - whiteboard style, hand-drawn flowchart...
2. **人物肖像手绘** - whiteboard drawing, hand-drawn portrait...
3. **自然风景速写** - whiteboard sketch, hand-drawn landscape...
4. **建筑/房屋草图** - whiteboard architecture sketch...
5. **动物简笔画** - whiteboard animal drawing...
6. **植物花卉手绘** - whiteboard botanical drawing...
7. **交通工具速写** - whiteboard vehicle sketch...
8. **食物美食简笔画** - whiteboard food illustration...
9. **日常物品素描** - whiteboard object drawing...
10. **抽象几何图案** - whiteboard geometric art...

**负向提示词：**
```
colorful, realistic, photorealistic, 3d render, complex details, 
gradient, painting, oil paint, watercolor, photograph, 
detailed texture, shadows, lighting effects, blurry...
```

#### 第五阶段：测试与优化 (13:30 - 15:00)

**第一轮测试：5张图片**
- ✅ 成功生成 5 张白板风格图片
- ✅ 自动选择最大分辨率图片
- ✅ 固定种子，风格一致
- ❌ 发现编码问题（emoji显示乱码）

**修复：**
- 创建 `batch_simple_run.py` 移除所有 emoji
- 使用 ASCII 字符替代

**第二轮测试：10张图片**
- ✅ 成功生成 5 张（预期10张）
- ❌ 第6张生成时 ComfyUI 崩溃
- ⚠️ 错误提示：需要更新 NVIDIA 驱动

**生成的图片统计：**
- 批次 1 (seed: 556439547): 5 张，总计 41.62 MB
- 批次 2 (seed: 599726597): 5 张，总计 35.87 MB
- 总计：10 张图片，77.48 MB

#### 第六阶段：GitHub 仓库准备 (15:00 - 15:30)

**Git 初始化：**
```bash
git init
git add .
git commit -m "Initial commit: ComfyUI batch image generation tool"
```

**创建 .gitignore：**
- 忽略生成的图片 (`generated_images_temp/`)
- 忽略工作流配置文件 (`workflow_api.json`)
- 忽略 Python 缓存文件

**创建文件：**
- `README.md` - 使用说明
- `whiteboard_prompts.py` - 提示词配置
- `develop_log.md` - 本开发日志

---

## 技术架构

### 项目结构
```
E:\comfyui_batch_generate\
├── batch_generator_pro.py      # 主程序（推荐）
├── batch_simple.py               # 简化版
├── batch_generate.py             # 完整版（CLI）
├── whiteboard_prompts.py         # 提示词配置
├── README.md                     # 文档
├── .gitignore                    # Git忽略规则
├── develop_log.md                # 开发日志（本文件）
└── generated_images_temp\        # 输出目录
    └── batch_*.png               # 生成的图片
```

### 核心模块

**1. ComfyUIBatchGenerator 类**
- `send_prompt()` - 发送API请求
- `wait_for_completion()` - 等待生成完成
- `get_images_from_history()` - 提取图片信息
- `download_image()` - 下载图片
- `update_workflow()` - 更新工作流配置
- `generate_single()` - 单张生成
- `run_batch()` - 批量生成主流程

**2. 配置管理**
```python
COMFYUI_SERVER = "127.0.0.1:8188"              # 服务器地址
NUM_IMAGES = 10                                 # 生成数量
START_SEED = None                               # 起始种子
SEED_MODE = "fixed"                             # 种子模式
TIMEOUT_SECONDS = 300                          # 超时时间
FILE_PREFIX = "batch"                          # 文件名前缀
```

**3. 提示词系统**
- 支持动态提示词列表
- 循环使用机制（提示词数量 < 生成数量时）
- 负向提示词过滤

---

## 遇到的问题与解决方案

### 问题 1：控制台编码错误
**现象：** UnicodeEncodeError: 'gbk' codec can't encode character
**原因：** Windows 控制台默认使用 GBK 编码，不支持 emoji
**解决：** 创建 `batch_simple_run.py`，移除所有 emoji，使用纯文本

### 问题 2：ComfyUI 生成多张不同分辨率图片
**现象：** 每次生成 3 张不同大小的图片
**原因：** 工作流中配置了多分辨率输出
**解决：** 实现智能选择，比较文件大小，只保存最大的那张

### 问题 3：ComfyUI 崩溃
**现象：** 生成第6张时崩溃，提示更新 NVIDIA 驱动
**原因：** GPU 内存不足或驱动兼容性问题
**解决：** 
- 检查驱动版本（当前：591.44，已是最新）
- 可能是显存不足，建议降低批次或关闭其他程序
- 已生成 5 张，可分批运行

### 问题 4：工作流配置文件缺失
**现象：** 首次运行提示找不到 `workflow_api.json`
**解决：** 
- 在 README 中详细说明导出步骤
- 添加错误提示引导用户操作

---

## 关键代码片段

### 智能图片选择（核心功能）
```python
def generate_single(self, index, workflow_template, prompt, seed):
    # 发送请求
    response = send_prompt(workflow)
    prompt_id = response['prompt_id']
    
    # 等待完成
    history = wait_for_completion(prompt_id, timeout=300)
    
    # 提取所有图片
    images = get_images_from_history(history)
    
    # 智能选择：找到最大的图片
    largest_img = None
    largest_size = 0
    
    for img_info in images:
        img_data = download_image_data(img_info)
        if len(img_data) > largest_size:
            largest_size = len(img_data)
            largest_img = img_data
    
    # 只保存最大的那张
    save_image(largest_img, save_path)
```

### 工作流动态更新
```python
def update_workflow(self, workflow, positive_prompt, seed):
    workflow = json.loads(json.dumps(workflow))  # 深拷贝
    
    for node_id, node in workflow.items():
        class_type = node.get('class_type', '').lower()
        inputs = node.get('inputs', {})
        
        # 更新正提示词
        if 'clip' in class_type and 'textencode' in class_type:
            if 'text' in inputs:
                inputs['text'] = positive_prompt
        
        # 更新种子
        if class_type in ['ksampler', 'randomnoise']:
            for key in ['seed', 'noise_seed']:
                if key in inputs:
                    inputs[key] = seed
                    break
    
    return workflow
```

---

## 性能数据

### 生成速度
- 单张平均耗时：105-107 秒
- 总耗时（5张）：约 9 分钟
- 总耗时（10张）：约 18 分钟（理论上）

### 文件大小
- 单张图片：6-10 MB（4K分辨率）
- 10张总计：约 70-80 MB

### 资源占用
- GPU：RTX 4060 Ti (16GB)
- 驱动版本：591.44
- CUDA 版本：13.1

---

## 使用说明

### 快速开始
```bash
cd E:\comfyui_batch_generate
python batch_generator_pro.py
```

### 配置修改
编辑 `batch_generator_pro.py`：
```python
NUM_IMAGES = 10                    # 修改生成数量
START_SEED = 12345                 # 修改种子
FILE_PREFIX = "my_batch"          # 修改前缀
```

### 提示词自定义
编辑 `PROMPTS_LIST` 列表，添加或修改提示词。

---

## 后续计划

### 短期（1-2周）
- [ ] 优化超时机制，支持断点续传
- [ ] 添加进度条显示
- [ ] 支持并发生成（如果显存允许）
- [ ] 添加图片预览功能

### 中期（1个月）
- [ ] 开发 GUI 界面
- [ ] 支持多工作流切换
- [ ] 添加图片分类管理
- [ ] 支持自定义保存路径

### 长期（3个月）
- [ ] 集成到 ComfyUI 作为插件
- [ ] 支持其他模型（SDXL、SD3等）
- [ ] 添加云端部署选项
- [ ] 开发 Web 界面

---

## 技术栈

- **语言**：Python 3.x
- **依赖**：urllib, json, pathlib, datetime
- **API**：ComfyUI REST API
- **版本控制**：Git
- **文档**：Markdown

---

## 参考资源

- ComfyUI GitHub: https://github.com/comfyanonymous/ComfyUI
- ComfyUI API 文档: https://docs.comfyui.com/
- 工作流导出说明: 右上角菜单 → Save (API Format)

---

## 作者信息

- 开发日期：2026-04-25
- 项目位置：E:\comfyui_batch_generate
- GitHub 仓库：待上传

---

## 更新记录

| 日期 | 版本 | 更新内容 |
|------|------|----------|
| 2026-04-25 | v1.0.0 | 初始版本，支持批量生成、智能选择、固定种子 |

---

**备注：**
- 本项目仅供学习和研究使用
- 生成的图片版权归使用者所有
- 请遵守相关法律法规和平台规定
