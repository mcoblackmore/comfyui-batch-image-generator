#!/usr/bin/env python3
"""
ComfyUI 批量生成 - 简化版 (无emoji版)
只需修改配置即可运行
"""

import json
import urllib.request
import urllib.parse
import os
import time
from datetime import datetime
from pathlib import Path
import random

# ==================== 简单配置 ====================

# ComfyUI 地址（默认本地 8188 端口）
COMFYUI_SERVER = "127.0.0.1:8188"

# 工作流文件路径（从 ComfyUI 导出为 API 格式）
WORKFLOW_JSON = r"E:\comfyui_batch_generate\workflow_api.json"

# 图片保存目录
SAVE_FOLDER = r"E:\comfyui_batch_generate\generated_images_temp"

# 生成数量
NUM_IMAGES = 5

# 起始种子（None 表示随机）
START_SEED = None

# 文件名前缀
FILE_PREFIX = "batch"

# ==================== 核心代码 ====================

def send_prompt(workflow):
    """发送生成请求"""
    data = json.dumps({"prompt": workflow}).encode()
    req = urllib.request.Request(f"http://{COMFYUI_SERVER}/prompt", data=data)
    response = urllib.request.urlopen(req).read()
    return json.loads(response)


def wait_and_get_images(prompt_id):
    """等待生成完成并获取图片列表"""
    while True:
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(f"http://{COMFYUI_SERVER}/history/{prompt_id}") as response:
                history = json.loads(response.read())
                if prompt_id in history:
                    outputs = history[prompt_id].get('outputs', {})
                    images = []
                    for node_id, output in outputs.items():
                        if 'images' in output:
                            for img in output['images']:
                                images.append(img)
                    return images
        except Exception as e:
            print(f"等待中... {e}")


def download_image(img_info, save_path):
    """下载单张图片"""
    params = urllib.parse.urlencode(img_info)
    url = f"http://{COMFYUI_SERVER}/view?{params}"
    
    with urllib.request.urlopen(url) as response:
        with open(save_path, 'wb') as f:
            f.write(response.read())
    return save_path


def set_seed_in_workflow(workflow, seed):
    """在工作流中设置种子"""
    for node_id, node in workflow.items():
        if 'inputs' in node:
            inputs = node['inputs']
            # 尝试找到种子输入
            for key in ['seed', 'noise_seed', 'random_seed']:
                if key in inputs:
                    inputs[key] = seed
                    return True
            # 有些节点可能在嵌套的 inputs 里
            for key, value in inputs.items():
                if isinstance(value, dict) and 'seed' in value:
                    value['seed'] = seed
                    return True
    return False


def generate_batch():
    """批量生成主函数"""
    print("="*50)
    print("ComfyUI Batch Generator")
    print("="*50)
    
    # 创建保存目录
    Path(SAVE_FOLDER).mkdir(parents=True, exist_ok=True)
    print(f"Save Folder: {SAVE_FOLDER}")
    print(f"Number of Images: {NUM_IMAGES}")
    print(f"Server: {COMFYUI_SERVER}")
    print("="*50)
    
    # 加载工作流
    if not os.path.exists(WORKFLOW_JSON):
        print(f"\nERROR: Workflow file not found!")
        print(f"Path: {WORKFLOW_JSON}")
        print("\nPlease export workflow from ComfyUI:")
        print("  1. Open your workflow in ComfyUI")
        print("  2. Click top-right menu (three dots)")
        print("  3. Select 'Save (API Format)'")
        print(f"  4. Save to: {WORKFLOW_JSON}")
        return
    
    with open(WORKFLOW_JSON, 'r', encoding='utf-8') as f:
        workflow_template = json.load(f)
    
    print(f"[OK] Workflow loaded\n")
    
    # 生成每张图片
    success_count = 0
    start_seed = START_SEED if START_SEED else random.randint(1, 999999999)
    
    for i in range(NUM_IMAGES):
        print(f"\n[{i+1}/{NUM_IMAGES}] Generating...")
        
        # 创建工作流副本并设置种子
        workflow = json.loads(json.dumps(workflow_template))
        current_seed = start_seed + i
        seed_set = set_seed_in_workflow(workflow, current_seed)
        
        if not seed_set:
            print("  Warning: Could not find seed node in workflow")
        
        try:
            # 发送请求
            response = send_prompt(workflow)
            prompt_id = response['prompt_id']
            print(f"  Task ID: {prompt_id}, Seed: {current_seed}")
            
            # 等待完成
            print("  Waiting for generation...", end="", flush=True)
            images = wait_and_get_images(prompt_id)
            print(" [Done]")
            
            # 保存图片
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            for idx, img_info in enumerate(images):
                filename = f"{FILE_PREFIX}_{i+1:04d}_{timestamp}_seed{current_seed}.png"
                save_path = os.path.join(SAVE_FOLDER, filename)
                download_image(img_info, save_path)
                print(f"  [Saved] {filename}")
                success_count += 1
            
            # 小延迟避免服务器过载
            if i < NUM_IMAGES - 1:
                time.sleep(0.5)
                
        except Exception as e:
            print(f"\n  [Error] {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print("\n" + "="*50)
    print(f"Batch Generation Complete!")
    print(f"  Success: {success_count}/{NUM_IMAGES}")
    print(f"  Save Location: {SAVE_FOLDER}")
    print("="*50)


if __name__ == "__main__":
    generate_batch()
