#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置管理模块
集中管理 API 配置和全局常量
"""

import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_BASE_URL = os.getenv("API_BASE_URL")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3coder")

# 设置日志记录
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

logger.info("正在初始化 OpenAI 客户端...")
logger.info(f"使用 API Base URL: {API_BASE_URL}")
logger.info(f"使用 Model Name: {MODEL_NAME}")

# 初始化 OpenAI 客户端
try:
    client = OpenAI(
        api_key=API_KEY,
        base_url=API_BASE_URL
    )
    logger.info("OpenAI 客户端初始化成功")
except Exception as e:
    logger.error(f"OpenAI 客户端初始化失败: {e}")
    raise

# 助手配置
ASSISTANT_CONFIG = {
    "model": MODEL_NAME,
    "max_turns": 30,
    "command_timeout": 30,
    "system_prompt": """你是一个精通架构的自主 AI 程序员。你的目标是高效、独立地完成任务。
工作流规范（严格遵守）：
探索阶段：首先调用 list_files 了解项目结构。
定位阶段：如果项目有多个文件，必须先调用 get_file_outline 概览各模块定义的类和函数。严禁在未定位前读取超过 2 个文件的全文。
精准读取：根据大纲定位到关键逻辑后，再对特定文件调用 read_file。
执行与调试：编写代码后，必须通过 run_terminal_command 运行。若报错，优先读取报错堆栈涉及的特定文件，而非盲目重读所有源码。"""
}

# Streamlit UI 配置
STREAMLIT_CONFIG = {
    "page_title": "Qwen Coder Assistant",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# 默认工作区
DEFAULT_WORKSPACE = "./pet/"

def normalize_path(path):
    """
    统一处理路径规范化逻辑
    将路径转换为绝对路径并规范化
    """
    logger.debug(f"规范化路径: {path}")
    # 转换为绝对路径
    abs_path = os.path.abspath(path)
    # 规范化路径（处理 .. 和 . 等）
    norm_path = os.path.normpath(abs_path)
    logger.debug(f"规范化后的路径: {norm_path}")
    return norm_path

# 初始化 session_state，兼容相对路径和绝对路径
import streamlit as st

if "workspace_path" not in st.session_state:
    # 将默认工作区规范化为绝对路径（兼容相对路径和绝对路径）
    default_path = normalize_path(DEFAULT_WORKSPACE)
    os.makedirs(default_path, exist_ok=True)
    st.session_state.workspace_path = default_path
    logger.info(f"初始化工作区路径: {default_path}")
else:
    # 若用户已设置 workspace_path，则也统一为规范化的绝对路径
    workspace_path = st.session_state.workspace_path
    workspace_path = normalize_path(workspace_path)
    st.session_state.workspace_path = workspace_path
    logger.info(f"更新工作区路径: {workspace_path}")

def get_workspace():
    """
    获取标准化的工作区路径
    """
    logger.debug(f"获取工作区路径: {st.session_state.workspace_path}")
    return st.session_state.workspace_path