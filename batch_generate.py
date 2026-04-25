#!/usr/bin/env python3
"""
ComfyUI 批量图片生成脚本
自动调用 ComfyUI API 进行批量生成并保存图片
"""

import json
import urllib.request
import urllib.parse
import os
import time
import random
import string
from datetime import datetime
from pathlib import Path

# ==================== 配置区域 ====================

# ComfyUI 服务器地址
SERVER_ADDRESS = "127.0.0.1:8188"
CLIENT_ID = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

# 输出目录
OUTPUT_DIR = r"E:\comfyui_batch_generate\generated_images_temp"

# 工作流文件路径（从 ComfyUI 导出为 API 格式的工作流 JSON）
WORKFLOW_FILE = r"E:\comfyui_batch_generate\workflow_api.json"

# ==================== 核心函数 ====================

def queue_prompt(prompt):
    """向 ComfyUI 发送生成请求"""
    p = {"prompt": prompt, "client_id": CLIENT_ID}
    data = json.dumps(p).encode('utf-8')
    req = urllib.request.Request(f"http://{SERVER_ADDRESS}/prompt", data=data)
    return json.loads(urllib.request.urlopen(req).read())


def get_image(filename, subfolder, folder_type):
    """从 ComfyUI 服务器获取图片数据"""
    data = {"filename": filename, "subfolder": subfolder, "type": folder_type}
    url_values = urllib.parse.urlencode(data)
    with urllib.request.urlopen(f"http://{SERVER_ADDRESS}/view?{url_values}") as response:
        return response.read()


def get_history(prompt_id):
    """获取任务历史记录"""
    with urllib.request.urlopen(f"http://{SERVER_ADDRESS}/history/{prompt_id}") as response:
        return json.loads(response.read())


def get_executing_node(ws_messages):
    """解析当前正在执行的节点"""
    for msg in ws_messages:
        if 'data' in msg:
            data = msg['data']
            if 'node' in data:
                return data['node']
    return None


def save_image_from_comfyui(image_data, filename, output_dir):
    """保存图片到指定目录"""
    output_path = Path(output_dir) / filename
    with open(output_path, "wb") as f:
        f.write(image_data)
    print(f"✅ 已保存: {output_path}")
    return str(output_path)


def wait_for_completion(prompt_id, timeout=300):
    """等待任务完成"""
    start_time = time.time()
    while time.time() - start_time < timeout:
        history = get_history(prompt_id)
        if prompt_id in history:
            return history[prompt_id]
        time.sleep(0.5)
    raise TimeoutError(f"任务超时 (>{timeout}秒)")


def extract_images_from_history(history, prompt_id):
    """从历史记录中提取生成的图片"""
    outputs = history.get('outputs', {})
    images = []
    
    for node_id, node_output in outputs.items():
        if 'images' in node_output:
            for image in node_output['images']:
                filename = image['filename']
                subfolder = image['subfolder']
                folder_type = image['type']
                
                # 获取图片数据
                image_data = get_image(filename, subfolder, folder_type)
                images.append({
                    'data': image_data,
                    'filename': filename
                })
    
    return images


def generate_single_image(prompt, seed=None, custom_filename=None):
    """
    生成单张图片
    
    Args:
        prompt: 工作流配置
        seed: 随机种子（可选）
        custom_filename: 自定义文件名（可选）
    
    Returns:
        保存的图片路径
    """
    # 如果指定了种子，更新工作流中的种子
    if seed is not None:
        for node_id, node in prompt.items():
            if 'inputs' in node:
                # 查找种子节点（通常是 KSampler 或 随机种子节点）
                if node.get('class_type', '').lower() in ['ksampler', 'randomnoise']:
                    if 'seed' in node['inputs']:
                        node['inputs']['seed'] = seed
                    elif 'noise_seed' in node['inputs']:
                        node['inputs']['noise_seed'] = seed
    
    # 发送生成请求
    print(f"🎨 正在生成图片...")
    if seed:
        print(f"   种子: {seed}")
    
    response = queue_prompt(prompt)
    prompt_id = response['prompt_id']
    print(f"   任务ID: {prompt_id}")
    
    # 等待完成
    print("⏳ 等待生成完成...")
    history = wait_for_completion(prompt_id)
    print("✅ 生成完成!")
    
    # 提取并保存图片
    images = extract_images_from_history(history, prompt_id)
    
    if not images:
        print("⚠️ 未找到生成的图片")
        return None
    
    # 保存图片
    saved_paths = []
    for i, img in enumerate(images):
        # 生成文件名
        if custom_filename:
            if len(images) > 1:
                filename = f"{custom_filename}_{i+1:03d}.png"
            else:
                filename = f"{custom_filename}.png"
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"generated_{timestamp}_{i+1:03d}.png"
        
        path = save_image_from_comfyui(img['data'], filename, OUTPUT_DIR)
        saved_paths.append(path)
    
    return saved_paths


def batch_generate(prompt, num_images=10, start_seed=None, seed_increment=1, prefix=""):
    """
    批量生成图片
    
    Args:
        prompt: 工作流配置
        num_images: 生成数量
        start_seed: 起始种子（随机生成如果为None）
        seed_increment: 种子递增步长
        prefix: 文件名前缀
    
    Returns:
        所有保存的图片路径列表
    """
    print(f"\n{'='*50}")
    print(f"🚀 开始批量生成: {num_images} 张图片")
    print(f"{'='*50}\n")
    
    # 如果没有指定起始种子，随机生成一个
    if start_seed is None:
        start_seed = random.randint(1, 1000000000)
        print(f"🎲 随机起始种子: {start_seed}")
    
    all_paths = []
    success_count = 0
    fail_count = 0
    
    for i in range(num_images):
        print(f"\n--- 生成进度: {i+1}/{num_images} ---")
        
        current_seed = start_seed + (i * seed_increment)
        custom_name = f"{prefix}_batch_{i+1:04d}_seed_{current_seed}" if prefix else f"batch_{i+1:04d}_seed_{current_seed}"
        
        try:
            paths = generate_single_image(prompt, seed=current_seed, custom_filename=custom_name)
            if paths:
                all_paths.extend(paths)
                success_count += 1
            else:
                fail_count += 1
        except Exception as e:
            print(f"❌ 生成失败: {e}")
            fail_count += 1
            continue
        
        # 短暂延迟，避免服务器压力过大
        if i < num_images - 1:
            time.sleep(0.5)
    
    # 打印总结
    print(f"\n{'='*50}")
    print(f"📊 批量生成完成!")
    print(f"   成功: {success_count} 张")
    print(f"   失败: {fail_count} 张")
    print(f"   保存位置: {OUTPUT_DIR}")
    print(f"{'='*50}\n")
    
    return all_paths


def load_workflow(workflow_file):
    """加载工作流 JSON 文件"""
    with open(workflow_file, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    print(f"✅ 已加载工作流: {workflow_file}")
    return workflow


def show_workflow_info(workflow):
    """显示工作流信息"""
    print(f"\n{'='*50}")
    print("📋 工作流信息:")
    print(f"{'='*50}")
    
    for node_id, node in workflow.items():
        class_type = node.get('class_type', 'Unknown')
        print(f"  节点 {node_id}: {class_type}")
    
    print(f"{'='*50}\n")


# ==================== 主程序 ====================

def main():
    print("🎨 ComfyUI 批量图片生成器")
    print(f"{'='*50}\n")
    
    # 确保输出目录存在
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    print(f"📁 输出目录: {OUTPUT_DIR}\n")
    
    # 检查工作流文件
    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ 错误: 找不到工作流文件: {WORKFLOW_FILE}")
        print("\n请从 ComfyUI 导出工作流为 API 格式:")
        print("  1. 在 ComfyUI 中打开你的工作流")
        print("  2. 点击菜单 → Save (API Format)")
        print(f"  3. 保存到: {WORKFLOW_FILE}")
        print("\n或者修改 WORKFLOW_FILE 变量指向你的工作流文件")
        return
    
    # 加载工作流
    try:
        workflow = load_workflow(WORKFLOW_FILE)
        show_workflow_info(workflow)
    except Exception as e:
        print(f"❌ 加载工作流失败: {e}")
        return
    
    # 交互式菜单
    while True:
        print("\n请选择操作:")
        print("  1. 批量生成图片")
        print("  2. 生成单张图片")
        print("  3. 查看工作流信息")
        print("  4. 退出")
        
        choice = input("\n输入选项 (1-4): ").strip()
        
        if choice == "1":
            # 批量生成
            try:
                num = int(input("生成数量 (默认 10): ") or "10")
                seed_input = input("起始种子 (留空随机): ").strip()
                start_seed = int(seed_input) if seed_input else None
                prefix = input("文件名前缀 (可选): ").strip()
                
                batch_generate(workflow, num_images=num, start_seed=start_seed, prefix=prefix)
            except ValueError as e:
                print(f"❌ 输入错误: {e}")
                continue
                
        elif choice == "2":
            # 单张生成
            try:
                seed_input = input("随机种子 (留空随机): ").strip()
                seed = int(seed_input) if seed_input else None
                custom_name = input("自定义文件名 (可选): ").strip() or None
                
                generate_single_image(workflow, seed=seed, custom_filename=custom_name)
            except ValueError as e:
                print(f"❌ 输入错误: {e}")
                continue
                
        elif choice == "3":
            show_workflow_info(workflow)
            
        elif choice == "4":
            print("👋 再见!")
            break
        else:
            print("❌ 无效选项")


# 快捷模式：直接运行批量生成
if __name__ == "__main__":
    import sys
    
    # 如果有命令行参数，使用快捷模式
    if len(sys.argv) > 1:
        # 命令行模式: python batch_generate.py <数量> [起始种子] [前缀]
        try:
            Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
            workflow = load_workflow(WORKFLOW_FILE)
            
            num = int(sys.argv[1])
            start_seed = int(sys.argv[2]) if len(sys.argv) > 2 else None
            prefix = sys.argv[3] if len(sys.argv) > 3 else ""
            
            batch_generate(workflow, num_images=num, start_seed=start_seed, prefix=prefix)
        except Exception as e:
            print(f"❌ 错误: {e}")
            print("用法: python batch_generate.py <数量> [起始种子] [前缀]")
    else:
        # 交互式模式
        main()
