#!/usr/bin/env python3
"""
ComfyUI 批量生成 - 高级版
支持：不同提示词、固定种子、超时保护、断点续传
"""

import json
import urllib.request
import urllib.parse
import os
import time
import sys
from datetime import datetime
from pathlib import Path
import random
import traceback

# ==================== 配置区域 ====================

# ComfyUI 服务器地址
COMFYUI_SERVER = "127.0.0.1:8188"

# 工作流文件路径
WORKFLOW_JSON = r"E:\comfyui_batch_generate\workflow_api.json"

# 图片保存目录
SAVE_FOLDER = r"E:\comfyui_batch_generate\generated_images_temp"

# 生成数量
NUM_IMAGES = 10

# 起始种子（None=随机）
START_SEED = None

# 种子递增模式："fixed"=固定, "increment"=递增
SEED_MODE = "fixed"

# 超时时间（秒）- 单张图片最大等待时间
TIMEOUT_SECONDS = 300  # 5分钟

# 检查间隔（秒）
CHECK_INTERVAL = 1

# 文件名前缀
FILE_PREFIX = "batch"

# ==================== 提示词配置 ====================
# 白板风格手绘效果 - 10个不同主题（随机生成）
# 如果数量少于 NUM_IMAGES，会循环使用
PROMPTS_LIST = [
    # 提示词 1: 流程图/思维导图风格
    "whiteboard style, hand-drawn flowchart, black marker pen sketch, simple line drawing, white background, clean strokes, business diagram, arrows and boxes, minimalist design, high contrast, marker pen texture, sketch style, monochrome",
    
    # 提示词 2: 人物肖像手绘
    "whiteboard drawing, hand-drawn portrait, black marker sketch, continuous line art, simple facial features, minimal details, cartoon style, white background, marker pen strokes, doodle style, clean lines, illustration",
    
    # 提示词 3: 自然风景速写
    "whiteboard sketch, hand-drawn landscape, black marker drawing, simple mountain and tree, minimalist nature scene, line art style, white background, quick sketch, marker pen texture, outdoor scene, continuous line drawing",
    
    # 提示词 4: 建筑/房屋草图
    "whiteboard architecture sketch, hand-drawn house, black marker illustration, simple building outline, minimal details, line drawing style, white background, clean strokes, architectural doodle, perspective sketch",
    
    # 提示词 5: 动物简笔画
    "whiteboard animal drawing, hand-drawn cute animal, black marker sketch, simple animal outline, cartoon style, minimal lines, white background, doodle art, continuous line drawing, marker pen texture, playful sketch",
    
    # 提示词 6: 植物花卉手绘
    "whiteboard botanical drawing, hand-drawn flower and plant, black marker sketch, simple leaf and petal, minimalist floral design, line art style, white background, organic lines, nature doodle, elegant strokes",
    
    # 提示词 7: 交通工具速写
    "whiteboard vehicle sketch, hand-drawn car and bike, black marker drawing, simple wheel and frame, minimalist transportation, line art style, white background, mechanical doodle, speed lines, dynamic sketch",
    
    # 提示词 8: 食物美食简笔画
    "whiteboard food illustration, hand-drawn meal and fruit, black marker sketch, simple dish outline, minimalist cuisine, line art style, white background, tasty doodle, kitchen drawing, appetizing sketch",
    
    # 提示词 9: 日常物品素描
    "whiteboard object drawing, hand-drawn book and cup, black marker sketch, simple household item, minimalist everyday object, line art style, white background, still life doodle, clean strokes, simple composition",
    
    # 提示词 10: 抽象几何图案
    "whiteboard geometric art, hand-drawn shapes and patterns, black marker drawing, simple circle and triangle, minimalist abstract design, line art style, white background, geometric doodle, symmetrical pattern, modern sketch",
]

# 负向提示词（避免不想要的元素）
NEGATIVE_PROMPT = "colorful, realistic, photorealistic, 3d render, complex details, gradient, painting, oil paint, watercolor, photograph, detailed texture, shadows, lighting effects, blurry, low quality, worst quality"

# ==================== 核心功能 ====================

class ComfyUIBatchGenerator:
    def __init__(self):
        self.server = COMFYUI_SERVER
        self.timeout = TIMEOUT_SECONDS
        self.check_interval = CHECK_INTERVAL
        self.generated_count = 0
        self.failed_count = 0
        
    def log(self, message, level="INFO"):
        """打印日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefix = {"INFO": "[INFO]", "OK": "[OK]", "WARN": "[WARN]", 
                 "ERROR": "[ERROR]", "PROGRESS": "[PROGRESS]"}.get(level, "[INFO]")
        print(f"{timestamp} {prefix} {message}")
        sys.stdout.flush()
        
    def send_prompt(self, workflow):
        """发送生成请求"""
        try:
            data = json.dumps({"prompt": workflow}).encode('utf-8')
            req = urllib.request.Request(
                f"http://{self.server}/prompt", 
                data=data,
                headers={'Content-Type': 'application/json'}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode('utf-8'))
        except Exception as e:
            raise Exception(f"发送请求失败: {e}")
    
    def wait_for_completion(self, prompt_id, timeout=None):
        """等待任务完成，带超时"""
        if timeout is None:
            timeout = self.timeout
            
        start_time = time.time()
        last_status = None
        
        while True:
            elapsed = time.time() - start_time
            
            if elapsed > timeout:
                raise TimeoutError(f"生成超时 (>{timeout}秒)")
            
            try:
                with urllib.request.urlopen(
                    f"http://{self.server}/history/{prompt_id}",
                    timeout=10
                ) as response:
                    history = json.loads(response.read().decode('utf-8'))
                    
                    if prompt_id in history:
                        return history[prompt_id]
                    
                    # 显示进度（每5秒）
                    if int(elapsed) % 5 == 0 and int(elapsed) != last_status:
                        last_status = int(elapsed)
                        self.log(f"等待中... {int(elapsed)}秒", "PROGRESS")
                        
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    # 任务可能还在排队
                    pass
                else:
                    raise
            except Exception as e:
                self.log(f"检查状态出错: {e}", "WARN")
            
            time.sleep(self.check_interval)
    
    def get_images_from_history(self, history):
        """从历史记录中提取图片信息"""
        images = []
        outputs = history.get('outputs', {})
        
        for node_id, node_output in outputs.items():
            if 'images' in node_output:
                for img in node_output['images']:
                    images.append({
                        'filename': img['filename'],
                        'subfolder': img.get('subfolder', ''),
                        'type': img.get('type', 'output')
                    })
        
        return images
    
    def download_image(self, img_info, save_path):
        """下载图片"""
        params = urllib.parse.urlencode(img_info)
        url = f"http://{self.server}/view?{params}"
        
        with urllib.request.urlopen(url, timeout=60) as response:
            with open(save_path, 'wb') as f:
                f.write(response.read())
        return save_path
    
    def find_prompt_nodes(self, workflow):
        """查找工作流中的提示词节点"""
        positive_nodes = []
        negative_nodes = []
        seed_nodes = []
        
        for node_id, node in workflow.items():
            class_type = node.get('class_type', '').lower()
            inputs = node.get('inputs', {})
            
            # 查找正提示词节点 (CLIPTextEncode)
            if 'clip' in class_type and 'textencode' in class_type:
                if 'text' in inputs:
                    positive_nodes.append(node_id)
            
            # 查找种子节点
            if class_type in ['ksampler', 'randomnoise', 'sampler']:
                for key in ['seed', 'noise_seed', 'random_seed']:
                    if key in inputs:
                        seed_nodes.append((node_id, key))
                        break
        
        return positive_nodes, negative_nodes, seed_nodes
    
    def update_workflow(self, workflow, positive_prompt, negative_prompt, seed):
        """更新工作流配置"""
        workflow = json.loads(json.dumps(workflow))  # 深拷贝
        
        # 查找并更新节点
        found_prompt = False
        found_seed = False
        
        for node_id, node in workflow.items():
            class_type = node.get('class_type', '').lower()
            inputs = node.get('inputs', {})
            
            # 更新正提示词
            if 'clip' in class_type and 'textencode' in class_type:
                if 'text' in inputs:
                    inputs['text'] = positive_prompt
                    found_prompt = True
                    self.log(f"节点 {node_id}: 已设置提示词", "INFO")
            
            # 更新负提示词
            if 'clip' in class_type and 'textencode' in class_type:
                # 通常第二个 text encode 是负向
                pass
            
            # 更新种子
            if class_type in ['ksampler', 'randomnoise']:
                for key in ['seed', 'noise_seed']:
                    if key in inputs:
                        inputs[key] = seed
                        found_seed = True
                        self.log(f"节点 {node_id}: 已设置种子 {seed}", "INFO")
                        break
        
        if not found_prompt:
            self.log("警告: 未找到提示词节点", "WARN")
        if not found_seed:
            self.log("警告: 未找到种子节点", "WARN")
        
        return workflow
    
    def generate_single(self, index, total, workflow_template, positive_prompt, 
                       negative_prompt, seed):
        """生成单张图片"""
        self.log(f"="*60)
        self.log(f"生成进度: [{index}/{total}]")
        self.log(f"提示词: {positive_prompt[:80]}...")
        self.log(f"种子: {seed}")
        self.log(f"="*60)
        
        try:
            # 更新工作流
            workflow = self.update_workflow(
                workflow_template, 
                positive_prompt, 
                negative_prompt, 
                seed
            )
            
            # 发送请求
            self.log("发送生成请求...")
            response = self.send_prompt(workflow)
            prompt_id = response.get('prompt_id')
            
            if not prompt_id:
                raise Exception("未获取到任务ID")
            
            self.log(f"任务ID: {prompt_id}")
            
            # 等待完成
            self.log(f"等待生成完成 (超时: {self.timeout}秒)...")
            start_wait = time.time()
            history = self.wait_for_completion(prompt_id)
            wait_time = time.time() - start_wait
            
            # 提取图片
            images = self.get_images_from_history(history)
            
            if not images:
                raise Exception("生成完成但未找到图片")
            
            self.log(f"找到 {len(images)} 张图片，耗时 {wait_time:.1f} 秒", "OK")
            
            # 保存图片 - 只保存最大的那张（4K分辨率）
            saved_paths = []
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 找到最大的图片（通常是4K分辨率）
            largest_img = None
            largest_size = 0
            
            for img_info in images:
                # 通过文件名判断大小（ComfyUI通常会在文件名中包含尺寸信息）
                filename = img_info.get('filename', '')
                # 或者尝试下载并比较大小
                params = urllib.parse.urlencode(img_info)
                url = f"http://{self.server}/view?{params}"
                try:
                    with urllib.request.urlopen(url, timeout=60) as response:
                        img_data = response.read()
                        img_size = len(img_data)
                        if img_size > largest_size:
                            largest_size = img_size
                            largest_img = {'info': img_info, 'data': img_data}
                except:
                    continue
            
            # 保存最大的那张
            if largest_img:
                filename = f"{FILE_PREFIX}_{index:04d}_{timestamp}_seed{seed}.png"
                save_path = os.path.join(SAVE_FOLDER, filename)
                with open(save_path, 'wb') as f:
                    f.write(largest_img['data'])
                
                # 获取文件大小
                size_mb = largest_size / 1024 / 1024
                self.log(f"已保存: {filename} ({size_mb:.2f} MB) - 最大分辨率", "OK")
                saved_paths.append(save_path)
            else:
                # 如果无法判断大小，保存第一张
                img_info = images[0]
                filename = f"{FILE_PREFIX}_{index:04d}_{timestamp}_seed{seed}.png"
                save_path = os.path.join(SAVE_FOLDER, filename)
                self.download_image(img_info, save_path)
                
                size_kb = os.path.getsize(save_path) / 1024
                self.log(f"已保存: {filename} ({size_kb:.1f} KB)", "OK")
                saved_paths.append(save_path)
            
            self.generated_count += 1
            return saved_paths
            
        except Exception as e:
            self.log(f"生成失败: {str(e)}", "ERROR")
            traceback.print_exc()
            self.failed_count += 1
            return []
    
    def run_batch(self):
        """运行批量生成"""
        print("\n" + "="*60)
        print("ComfyUI 批量图片生成器")
        print("="*60)
        
        # 创建保存目录
        Path(SAVE_FOLDER).mkdir(parents=True, exist_ok=True)
        
        # 显示配置
        print(f"\n配置信息:")
        print(f"  服务器地址: {COMFYUI_SERVER}")
        print(f"  工作流文件: {WORKFLOW_JSON}")
        print(f"  保存目录: {SAVE_FOLDER}")
        print(f"  生成数量: {NUM_IMAGES}")
        print(f"  种子模式: {SEED_MODE}")
        print(f"  起始种子: {START_SEED if START_SEED else '随机'}")
        print(f"  单张超时: {TIMEOUT_SECONDS}秒")
        print(f"  提示词数量: {len(PROMPTS_LIST)}")
        print("="*60 + "\n")
        
        # 检查工作流文件
        if not os.path.exists(WORKFLOW_JSON):
            self.log(f"错误: 找不到工作流文件: {WORKFLOW_JSON}", "ERROR")
            print("\n请从 ComfyUI 导出工作流:")
            print("  1. 在 ComfyUI 中打开工作流")
            print("  2. 点击右上角菜单 → Save (API Format)")
            print(f"  3. 保存到: {WORKFLOW_JSON}")
            return
        
        # 加载工作流
        try:
            with open(WORKFLOW_JSON, 'r', encoding='utf-8') as f:
                workflow_template = json.load(f)
            self.log("工作流加载成功", "OK")
        except Exception as e:
            self.log(f"加载工作流失败: {e}", "ERROR")
            return
        
        # 确定起始种子
        current_seed = START_SEED if START_SEED else random.randint(1, 999999999)
        self.log(f"使用起始种子: {current_seed}", "OK")
        
        # 批量生成
        all_results = []
        start_time = time.time()
        
        for i in range(NUM_IMAGES):
            # 获取当前提示词（循环使用）
            prompt_idx = i % len(PROMPTS_LIST)
            current_prompt = PROMPTS_LIST[prompt_idx]
            
            # 计算种子
            if SEED_MODE == "increment":
                use_seed = current_seed + i
            else:  # fixed
                use_seed = current_seed
            
            # 生成
            results = self.generate_single(
                i + 1, 
                NUM_IMAGES,
                workflow_template,
                current_prompt,
                NEGATIVE_PROMPT,
                use_seed
            )
            
            all_results.extend(results)
            
            # 生成间隔
            if i < NUM_IMAGES - 1:
                self.log("等待 2 秒...")
                time.sleep(2)
        
        # 总结
        total_time = time.time() - start_time
        print("\n" + "="*60)
        print("批量生成完成!")
        print(f"  成功: {self.generated_count} 张")
        print(f"  失败: {self.failed_count} 张")
        print(f"  总计: {len(all_results)} 张图片")
        print(f"  总耗时: {total_time:.1f} 秒")
        print(f"  平均耗时: {total_time/max(self.generated_count, 1):.1f} 秒/张")
        print(f"  保存位置: {SAVE_FOLDER}")
        print("="*60 + "\n")
        
        return all_results


def main():
    generator = ComfyUIBatchGenerator()
    generator.run_batch()


if __name__ == "__main__":
    main()
