# core.py
import json
import traceback
from config import client, ASSISTANT_CONFIG
from tools import tools_map, tool_functions

def manage_context(messages, token_limit=12000):
    """
    极简版上下文压缩：
    1. 保留 System Prompt
    2. 如果有 read_file 的巨大输出，且不是最后一轮，则精简它
    """
    optimized_msgs = []
    for i, msg in enumerate(messages):
        # 总是保留 System 和最后一轮对话
        if i == 0 or i >= len(messages) - 2:
            optimized_msgs.append(msg)
            continue
        
        # 压缩过长的读取文件记录
        if msg.get("role") == "tool" and len(msg.get("content", "")) > 2000:
            # 提取前 100 个字符作为线索，其余丢弃
            short_content = msg["content"][:100] + "... [内容已由系统自动压缩以加速响应]"
            optimized_msgs.append({"role": "tool", "content": short_content, "tool_call_id": msg["tool_call_id"]})
        else:
            optimized_msgs.append(msg)
            
    return optimized_msgs

def run_assistant(user_prompt):
    """
    核心助手逻辑函数 - 使用非流式 API（避免 OpenAI 库的流处理 bug）
    在 UI 层实现字符级流式显示
    """
    messages = [
        {"role": "system", "content": ASSISTANT_CONFIG["system_prompt"]},
        {"role": "user", "content": user_prompt}
    ]

    max_turns = ASSISTANT_CONFIG["max_turns"]
    turn_count = 0

    while turn_count < max_turns:
        turn_count += 1
        
        try:
            # 上下文压缩：避免 Token 超限
            messages = manage_context(messages)
            
            # ===== 使用非流式，直接获取完整响应 =====
            response = client.chat.completions.create(
                model=ASSISTANT_CONFIG["model"],
                messages=messages,
                tools=tool_functions,
                stream=False
            )

            # 解析响应 - 简单直接
            resp_msg = response.choices[0].message
            finish_reason = response.choices[0].finish_reason
            
            full_content = resp_msg.content or ""
            tool_calls = resp_msg.tool_calls or []
            
            # 字符级流式输出（在 UI 层显示流式效果）
            if full_content:
                for char in full_content:
                    yield {"type": "text", "content": char}
            
            # 添加助手消息到历史
            assistant_message = {"role": "assistant", "content": full_content}
            if tool_calls:
                assistant_message["tool_calls"] = tool_calls
            messages.append(assistant_message)
            
            # 判断是否需要执行工具
            if tool_calls and finish_reason == "tool_calls":
                yield {"type": "status", "content": "🔧 调用工具中..."}
                
                for tool_call in tool_calls:
                    try:
                        func_name = tool_call.function.name
                        tool_id = tool_call.id
                        arguments_str = tool_call.function.arguments
                        
                        func_args = {}
                        target_info = "" # 用于显示的额外信息（文件名）
                        
                        if arguments_str:
                            func_args = json.loads(arguments_str)
                            
                            # 尝试提取文件名或路径用于展示
                            if "file_path" in func_args:
                                target_info = f" -> 📄 {func_args['file_path']}"
                            elif "path" in func_args:
                                target_info = f" -> 📂 {func_args['path']}"
                            elif "command" in func_args:
                                # 如果是命令，显示前50个字符
                                cmd = func_args['command']
                                short_cmd = cmd[:50] + "..." if len(cmd) > 50 else cmd
                                target_info = f" -> 💻 {short_cmd}"
                                    
                        
                        yield {"type": "status", "content": f"📝 执行: {func_name}{target_info}"}
                        
                        # 执行工具
                        result_str = ""
                        if func_name in tools_map:
                            try:
                                result = tools_map[func_name](**func_args)
                                result_str = str(result)
                                yield {"type": "tool_output", "content": result_str[:1000]+ "..." if len(result_str) > 1000 else result_str}
                            except Exception as e:
                                result_str = f"工具执行错误: {str(e)}"
                                yield {"type": "error", "content": f"❌ {func_name} 执行失败: {str(e)}"}
                        else:
                            result_str = f"未知工具: {func_name}"
                            yield {"type": "error", "content": f"❌ 未知工具: {func_name}"}
                        
                        # 添加工具调用结果到消息历史
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_id,
                            "name": func_name,
                            "content": result_str
                        })
                    
                    except Exception as e:
                        error_msg = f"工具调用异常: {str(e)}"
                        yield {"type": "error", "content": error_msg}
                        # 添加错误消息到历史
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "name": tool_call.function.name,
                            "content": error_msg
                        })
                
                # 工具调用完毕后，继续下一轮循环（让模型继续对话）
                continue
            
            else:
                # 没有工具调用，模型给出了最终答案
                yield {"type": "status", "content": "✅ 任务完成"}
                break
            
        except Exception as e:
            error_msg = f"助手执行错误: {str(e)}"
            yield {"type": "error", "content": error_msg}
            print(f"[错误追踪]\n{traceback.format_exc()}")
            break
    
    if turn_count >= max_turns:
        yield {"type": "error", "content": "❌ 达到最大轮数限制"}
