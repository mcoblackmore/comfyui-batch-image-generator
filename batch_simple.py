#!/usr/bin/env python3
"""
ComfyUI 批量生成 - 简化版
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
import string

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
    return False


def generate_batch():
    """批量生成主函数"""
    print("[ART] ComfyUI 批量生成器")
    print("="*50)
    
    # 创建保存目录
    Path(SAVE_FOLDER).mkdir(parents=True, exist_ok=True)
    print(f"[DIR] 保存目录: {SAVE_FOLDER}")
    print(f"[IMG]  生成数量: {NUM_IMAGES}")
    print(f"[LINK] 服务器: {COMFYUI_SERVER}")
    print("="*50)
    
    # 加载工作流
    if not os.path.exists(WORKFLOW_JSON):
        print(f"\n[ERR] 错误: 找不到工作流文件!")
        print(f"   路径: {WORKFLOW_JSON}")
        print("\n请按以下步骤导出工作流:")
        print("  1. 在 ComfyUI 中打开你的工作流")
        print("  2. 点击右上角菜单 (三个点)")
        print("  3. 选择 'Save (API Format)' 或 '保存(API格式)'")
        print(f"  4. 保存到: {WORKFLOW_JSON}")
        return
    
    with open(WORKFLOW_JSON, 'r', encoding='utf-8') as f:
        workflow_template = json.load(f)
    
    print(f"[OK] 工作流已加载\n")
    
    # 生成每张图片
    success_count = 0
    start_seed = START_SEED if START_SEED else random.randint(1, 999999999)
    
    for i in range(NUM_IMAGES):
        print(f"\n[{i+1}/{NUM_IMAGES}] 正在生成...")
        
        # 创建工作流副本并设置种子
        workflow = json.loads(json.dumps(workflow_template))
        current_seed = start_seed + i
        set_seed_in_workflow(workflow, current_seed)
        
        try:
            # 发送请求
            response = send_prompt(workflow)
            prompt_id = response['prompt_id']
            print(f"   任务ID: {prompt_id}, 种子: {current_seed}")
            
            # 等待完成
            print("   等待生成...", end="", flush=True)
            images = wait_and_get_images(prompt_id)
            print(" [OK] 完成!")
            
            # 保存图片
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            for idx, img_info in enumerate(images):
                filename = f"{FILE_PREFIX}_{i+1:04d}_{timestamp}_seed{current_seed}.png"
                save_path = os.path.join(SAVE_FOLDER, filename)
                download_image(img_info, save_path)
                print(f"   [SAVE] 已保存: {filename}")
                success_count += 1
            
            # 小延迟避免服务器过载
            if i < NUM_IMAGES - 1:
                time.sleep(0.5)
                
        except Exception as e:
            print(f"\n   [ERR] 错误: {e}")
            continue
    
    print("\n" + "="*50)
    print(f"[OK] 批量生成完成!")
    print(f"   成功: {success_count}/{NUM_IMAGES}")
    print(f"   保存位置: {SAVE_FOLDER}")
    print("="*50)


if __name__ == "__main__":
    generate_batch()

