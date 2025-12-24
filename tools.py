#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
工具函数模块
包含所有文件操作相关的工具函数
"""

import os
from config import client, get_workspace

def list_files(path="."):
    target_path = os.path.join(get_workspace(), path)
    try:
        files = os.listdir(target_path)
        return f"目录 {path} 下文件: {', '.join(files)}"
    except Exception as e:
        return str(e)


def read_file(file_path):
    full_path = os.path.join(get_workspace(), file_path)
    
    # 定义尝试编码的顺序
    encodings = ['utf-8', 'gbk', 'utf-16', 'ascii']
    
    last_error = ""
    for enc in encodings:
        try:
            with open(full_path, 'r', encoding=enc) as f:
                content = f.read()
                # 如果成功读取，直接返回
                return content
        except UnicodeDecodeError as e:
            last_error = str(e)
            continue # 尝试下一个编码
        except Exception as e:
            return f"读取失败({file_path}): {str(e)}"
            
    return f"读取失败({file_path}): 无法通过已知编码({', '.join(encodings)})解析文件。最后报错: {last_error}"

def write_file(file_path, content):
    full_path = os.path.join(get_workspace(), file_path)
    try:
        # 确保目标文件夹存在
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功写入: {file_path}"
    except Exception as e:
        return f"写入失败: {str(e)}"

# run_terminal_command 同理，在执行前切换 cwd
def run_terminal_command(command):
    import platform, subprocess
    if platform.system() == "Windows" and command.strip().startswith("ls "):
        command = command.replace("ls ", "dir ", 1) # Windows 下用 dir 替代 ls
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30,
            cwd=get_workspace() # 关键：在工作区目录下执行命令
        )
        return f"输出:\n{result.stdout}\n错误:\n{result.stderr}"
    except Exception as e:
        return str(e)

def get_file_outline(path="."):
    """
    获取工作区中指定路径的 Python 文件或目录的 def 和 class 大纲（不读代码细节）
    如果 path 是文件，则只处理该文件；如果是目录，则遍历所有 .py 文件
    用于模型先概览代码结构，再精准读取
    """
    target_path = os.path.join(get_workspace(), path)
    outline = []
    ignore_dirs = {'.git', '.venv', '__pycache__', 'node_modules', '.idea', '.vscode'}
    
    if os.path.isfile(target_path) and target_path.endswith('.py'):
        # 处理单个文件
        rel_path = path
        try:
            with open(target_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            defs_classes = []
            for line in lines:
                stripped = line.strip()
                if stripped.startswith('def ') or stripped.startswith('class '):
                    defs_classes.append(stripped)
            
            if defs_classes:
                outline.append(f"{rel_path}:")
                outline.extend(f"  {item}" for item in defs_classes)
            else:
                outline.append(f"{rel_path}: 未找到 def/class 定义")
                
        except Exception as e:
            outline.append(f"{rel_path}: 读取失败 - {str(e)}")
    
    elif os.path.isdir(target_path):
        # 处理目录
        for root, dirs, files in os.walk(target_path):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            for file in files:
                if file.endswith('.py'):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, get_workspace())
                    
                    try:
                        with open(full_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                        
                        defs_classes = []
                        for line in lines:
                            stripped = line.strip()
                            if stripped.startswith('def ') or stripped.startswith('class '):
                                defs_classes.append(stripped)
                        
                        if defs_classes:
                            outline.append(f"{rel_path}:")
                            outline.extend(f"  {item}" for item in defs_classes)
                            outline.append("")  # 空行分隔
                        
                    except Exception as e:
                        outline.append(f"{rel_path}: 读取失败 - {str(e)}")
    else:
        return f"路径 {path} 不是有效的 Python 文件或目录"
    
    return "\n".join(outline) if outline else "未找到 Python 文件或无 def/class 定义"

# 工具字典，方便程序根据模型指令查找函数
tools_map = {
    "list_files": list_files,
    "read_file": read_file,
    "write_file": write_file,
    "run_terminal_command": run_terminal_command,
    "get_file_outline": get_file_outline
}

# 工具函数列表，用于模型调用
tool_functions = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "parameters": {"type": "object", "properties": { "file_path": {"type": "string"}, "content": {"type": "string"}}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_terminal_command",
            "parameters": {"type": "object", "properties": {"command": {"type": "string"}}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_file_outline",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}}
        }
    }
]

# 导出工具映射和函数列表供其他模块使用
__all__ = ['tools_map', 'tool_functions', 'client']