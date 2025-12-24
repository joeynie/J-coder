# ui.py
import streamlit as st
import tkinter as tk
from tkinter import filedialog
import os
from config import STREAMLIT_CONFIG, get_workspace
from core import run_assistant

def select_folder():
    # 创建隐藏的 Tkinter 窗口
    root = tk.Tk()
    root.withdraw()
    # 确保窗口置顶
    root.attributes('-topmost', True)
    folder_path = filedialog.askdirectory(initialdir=get_workspace())
    root.destroy()
    if folder_path:
        st.session_state.workspace_path = folder_path
        st.rerun()

def main():
    st.set_page_config(
        page_title=STREAMLIT_CONFIG["page_title"],
        layout=STREAMLIT_CONFIG["layout"],
        initial_sidebar_state=STREAMLIT_CONFIG["initial_sidebar_state"]
    )

    # 注入 CSS：增大字体与行间距，优化聊天显示密度
    st.markdown(
        """
        <style>
        html, body, .block-container { font-size: 16px !important; }
        .stMarkdown, .stText, .streamlit-expanderHeader { line-height: 1.4 !important; }
        .stChatMessage div, .stChatMessage p { font-size: 15px !important; line-height:1.4 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("🤖 Qwen Coder Pro")
    st.markdown("---")

    with st.sidebar:
        st.header("📁 工作区管理")
        
        # 显示当前路径
        st.info(f"当前目录: \n`{get_workspace()}`")
        
        # 正常选择文件夹按钮
        if st.button("📂 选择新工作区"):
            select_folder()
            
        st.markdown("---")
        
        if st.button("🔄 刷新文件列表"):
            st.rerun()
            
        # 展示文件树
        try:
            files = os.listdir(get_workspace())
            if not files:
                st.write("文件夹为空")
            else:
                st.code("\n".join(files))
        except Exception as e:
            st.error(f"无法读取: {e}")

    # 初始化消息
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 渲染历史
    for msg in st.session_state.messages:
        # 只显示用户和助手的文本消息，隐藏工具调用的中间过程
        if msg["role"] in ["user", "assistant"] and "tool_calls" not in msg:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # 输入框
    if prompt := st.chat_input("输入指令 (例如: 查看当前目录下有什么文件)"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            status_box = st.status("🧠 思考中...", expanded=True)
            response_placeholder = st.empty()
            full_response = ""
            
            try:
                for step in run_assistant(prompt):
                    # 1. 文本流
                    if step["type"] == "text":
                        full_response += step["content"]
                        response_placeholder.markdown(full_response + "▌")
                    
                    # 2. 状态信息 (显示在 status box 里)
                    elif step["type"] == "status":
                        status_box.write(f"{step['content']}")
                    
                    # 3. 工具输出
                    elif step["type"] == "tool_output":
                        status_box.code(step["content"]) # 使用代码块显示，更清晰
                    
                    # 4. 错误信息
                    elif step["type"] == "error":
                        status_box.error(step["content"])
                
                response_placeholder.markdown(full_response)
                status_box.update(label="✅ 执行完毕", state="complete", expanded=False)
                
                # 保存结果
                st.session_state.messages.append({"role": "assistant", "content": full_response})

            except Exception as e:
                status_box.update(label="❌ 发生异常", state="error", expanded=True)
                status_box.error(str(e))
                st.session_state.messages.append({"role": "assistant", "content": f"发生错误: {str(e)}"})

if __name__ == "__main__":
    main()