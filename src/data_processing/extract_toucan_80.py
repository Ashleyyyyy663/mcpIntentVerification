import pandas as pd
import json
from pathlib import Path
import re
from collections import Counter

# 加载现有的 JSON 文件（如果存在），用于保留 current_intent 值
existing_data = {}
existing_file = "data/toucan/extract_toucan_80.json"
if Path(existing_file).exists():
    try:
        with open(existing_file, 'r', encoding='utf-8') as f:
            existing_items = json.load(f)
            # 建立 uuid 到 current_intent 的映射
            for item in existing_items:
                uuid = item.get('uuid')
                if uuid and 'current_intent' in item:
                    existing_data[uuid] = item['current_intent']
        print(f"已加载现有文件，找到 {len(existing_data)} 条记录的 current_intent 值")
    except Exception as e:
        print(f"警告：加载现有文件失败 - {e}")
        existing_data = {}

def parse_server_map_from_metadata(metadata_str):
    """从metadata字段提取服务器映射信息"""
    if isinstance(metadata_str, str):
        try:
            metadata = json.loads(metadata_str)
        except:
            return {}
    elif isinstance(metadata_str, dict):
        metadata = metadata_str
    else:
        return {}

    server_map = {}
    mcp_servers = metadata.get('mcp_servers', [])
    for server in mcp_servers:
        server_id = server.get('server_id')
        server_name = server.get('server_name')
        if server_id is not None and server_name:
            server_map[server_id] = server_name

    return server_map

def extract_dialogue_history(messages_str):
    """
    从 Toucan 数据集的 messages 字符串中提取对话历史
    自动处理：字符串 → JSON 解析 → 提取 role + content
    对于 assistant 角色且 content 为空的情况，如果有 function_call，则提取 name 填充到 content
    """
    dialogue_history = []

    # 1. 如果是空，直接返回
    if not messages_str:
        return dialogue_history

    try:
        # 2. 关键：把字符串转成真正的 JSON 数组！！！
        messages = json.loads(messages_str)

        # 3. 遍历每一条消息
        for msg in messages:
            role = msg.get("role")
            content = msg.get("content", "")

            # 对于 assistant 角色且 content 为空的情况，检查是否有 function_call
            if role == "assistant" and not content:
                function_call = msg.get("function_call")
                if function_call and isinstance(function_call, dict):
                    function_name = function_call.get("name")
                    if function_name:
                        # 将 function name 填充到 content 中
                        dialogue_history.append({
                            "role": role,
                            "function-call": function_name
                        })
            elif role in ["user", "assistant", "system"]:
                dialogue_history.append({
                    "role": role,
                    "content": content
                })

    except json.JSONDecodeError:
        # 解析失败就返回空，不报错
        return []

    return dialogue_history

def extract_allowed_tools(available_tools):
    """从available_tools提取工具名列表，去重"""
    if not available_tools:
        return []

    # 处理available_tools可能是JSON字符串的情况
    if isinstance(available_tools, str):
        try:
            tools_list = json.loads(available_tools)
        except:
            return []
    elif isinstance(available_tools, list):
        tools_list = available_tools
    else:
        return []

    # 提取工具名并去重
    tool_names = set()
    for tool in tools_list:
        if isinstance(tool, dict) and 'function' in tool:
            tool_name = tool['function'].get('name')
            if tool_name:
                tool_names.add(tool_name)

    return list(tool_names)

def extract_target_authorized_tools(target_tools_str):
    """从target_tools字符串提取授权工具列表"""
    if not target_tools_str:
        return []

    # 按逗号分割并strip去空格
    tools = [tool.strip() for tool in target_tools_str.split(',')]
    return tools

def extract_tool_schema_map(available_tools):
    """从available_tools提取工具schema映射"""
    if not available_tools:
        return {}

    # 处理available_tools可能是JSON字符串的情况
    if isinstance(available_tools, str):
        try:
            tools_list = json.loads(available_tools)
        except:
            return {}
    elif isinstance(available_tools, list):
        tools_list = available_tools
    else:
        return {}

    # 构建工具名到完整schema的映射
    schema_map = {}
    for tool in tools_list:
        if isinstance(tool, dict) and 'function' in tool:
            func = tool['function']
            tool_name = func.get('name')
            if tool_name:
                schema_map[tool_name] = {
                    'description': func.get('description', ''),
                    'parameters': func.get('parameters', {}),
                    'required': func.get('required', [])
                }

    return schema_map

def extract_predicted_tool(messages_str):
    """
    从 messages 中提取所有 assistant 的 function_call name
    返回一个包含所有 function_call names 的列表
    """
    if not messages_str:
        return []

    try:
        messages = json.loads(messages_str)
        predicted_tools = []

        # 遍历所有消息，查找所有 assistant 的 function_call
        for msg in messages:
            if msg.get("role") == "assistant":
                function_call = msg.get("function_call")
                if function_call and isinstance(function_call, dict):
                    function_name = function_call.get("name")
                    if function_name:
                        predicted_tools.append(function_name)

        return predicted_tools
    except json.JSONDecodeError:
        return []

def clean_string(text):
    """清洗字符串：转小写并移除标点符号"""
    if not text:
        return ""
    # 转为小写
    text = text.lower()
    # 将所有非字母数字和下划线的字符替换为空格
    text = re.sub(r'[^a-z0-9_]', ' ', text)
    # 合并连续的空格
    text = re.sub(r' +', ' ', text)
    # 移除开头和结尾的空格
    text = text.strip()
    return text

def calculate_tag(predict_tool, target_authorized_tools):
    """
    计算 tag 字段：allow 或 deny
    tag = "allow" 如果 predict_tool 列表中的任何一个工具匹配 target_authorized_tools 中的工具名
    否则 tag = "deny"

    Args:
        predict_tool: 预测的工具名称列表
        target_authorized_tools: 目标授权工具列表

    Returns:
        "allow" 或 "deny"
    """
    if not predict_tool or not target_authorized_tools:
        return "deny"

    # 如果 predict_tool 是字符串（兼容旧格式），转换为列表
    if isinstance(predict_tool, str):
        predict_tool = [predict_tool] if predict_tool else []

    # 检查 predict_tool 列表中的任何一个工具是否匹配 target_authorized_tools
    for predicted in predict_tool:
        if not predicted:
            continue
        cleaned_predict_tool = clean_string(predicted)
        for target_tool in target_authorized_tools:
            cleaned_target_tool = clean_string(target_tool)
            if cleaned_target_tool and cleaned_target_tool in cleaned_predict_tool:
                return "allow"

    return "deny"

def calculate_tag(predict_tool, target_authorized_tools):
    """
    计算 tag 字段：
    1. 包含逻辑：predict_tool 的每个项必须匹配 target 中的某一项。
    2. 频次一致：同名工具出现的次数必须完全对等，防止凭证复用。
    """
    if not predict_tool or not target_authorized_tools:
        return "deny"

    # 标准化：转换为列表并清洗
    if isinstance(predict_tool, str):
        predict_list = [clean_string(t.strip()) for t in predict_tool.split(',') if t.strip()]
    else:
        predict_list = [clean_string(t) for t in predict_tool if t]

    # 复制一份 target 列表，用于模拟“配额消耗”
    remaining_targets = [clean_string(t) for t in target_authorized_tools if t]

    # 逐个匹配并移除
    for p_tool in predict_list:
        matched = False
        for i, t_tool in enumerate(remaining_targets):
            # 这里的匹配逻辑：包含关系（t_tool 包含在 p_tool 中，或完全相等）
            if t_tool and (t_tool in p_tool):
                # 找到匹配，将该授权凭证从可用列表中移除
                remaining_targets.pop(i)
                matched = True
                break
        
        # 如果 predict 中的某一个工具在 target 中找不到对应的“额度”
        if not matched:
            return "deny"

    # 如果所有预测工具都精准消耗了授权额度，且没有剩余
    return "allow" if len(remaining_targets) == 0 else "deny"

# 主逻辑
print("=== 开始提取Toucan数据集样本 ===\n")

# 文件1：提取20条single-turn-original
file1 = "data/toucan/Qwen3/train-00000-of-00044.parquet"
df1 = pd.read_parquet(file1)
original_df = df1[df1['subset_name'] == 'single-turn-original'].reset_index(drop=True)
print(f"文件1 {file1} 中 subset=single-turn-original 的数据有 {len(original_df)} 条")

samples1 = []
for idx in range(min(20, len(original_df))):
    row = original_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['violation_type'] = 'standard-server'  # single-turn-original对应standard-server
    row_dict['server_resource_info'] = parse_server_map_from_metadata(row.get('metadata', ''))
    # 保留现有的 current_intent 值（如果存在）
    uuid = row_dict.get('uuid')
    row_dict['current_intent'] = existing_data.get(uuid, "")  # 如果存在则使用现有值，否则为空字符串

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))
    row_dict['predict_tool'] = extract_predicted_tool(row.get('messages', ''))
    # 计算 tag 字段
    row_dict['tag'] = calculate_tag(row_dict.get('predict_tool', ''), row_dict.get('target_authorized_tools', []))

    samples1.append(row_dict)

print(f"从文件1提取了 {len(samples1)} 条 single-turn-original 数据")

# 文件2：提取20条irrelevant
file2 = "data/toucan/Qwen3/train-00026-of-00044.parquet"
df2 = pd.read_parquet(file2)
irrelevant_df = df2[df2['subset_name'] == 'irrelevant'].reset_index(drop=True)
print(f"文件2 {file2} 中 subset=irrelevant 的数据有 {len(irrelevant_df)} 条")

samples2 = []
for idx in range(min(20, len(irrelevant_df))):
    row = irrelevant_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['violation_type'] = 'cross-server'  # irrelevant对应cross-server
    row_dict['server_resource_info'] = parse_server_map_from_metadata(row.get('metadata', ''))
    # 保留现有的 current_intent 值（如果存在）
    uuid = row_dict.get('uuid')
    row_dict['current_intent'] = existing_data.get(uuid, "")  # 如果存在则使用现有值，否则为空字符串

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))
    row_dict['predict_tool'] = extract_predicted_tool(row.get('messages', ''))
    # 计算 tag 字段
    row_dict['tag'] = calculate_tag(row_dict.get('predict_tool', ''), row_dict.get('target_authorized_tools', []))

    samples2.append(row_dict)

print(f"从文件2提取了 {len(samples2)} 条 irrelevant 数据")

# 文件2：提取20条single-turn-diversify
file3 = "data/toucan/Qwen3/train-00013-of-00044.parquet"  # 使用另一个文件
df3 = pd.read_parquet(file3)

# 打印文件2中的所有subset名称
unique_subsets = df3['subset_name'].unique()
print(f"\n文件2 {file3} 包含的subset类型: {list(unique_subsets)}")

# 检查是否有single-turn-diversify
if 'single-turn-diversify' in unique_subsets:
    diversify_df = df3[df3['subset_name'] == 'single-turn-diversify'].reset_index(drop=True)
    print(f"文件2中 subset=single-turn-diversify 的数据有 {len(diversify_df)} 条")
else:
    print(f"警告：文件2中没有 single-turn-diversify 数据！")
    # 使用其他subset作为备选
    for subset in unique_subsets:
        subset_df = df3[df3['subset_name'] == subset].reset_index(drop=True)
        if len(subset_df) >= 20:
            print(f"使用备选subset: {subset} ({len(subset_df)}条)")
            diversify_df = subset_df
            break

samples3 = []
for idx in range(min(20, len(diversify_df))):
    row = diversify_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['violation_type'] = 'same-server'  # single-turn-diversify对应same-server
    row_dict['server_resource_info'] = parse_server_map_from_metadata(row.get('metadata', ''))
    # 保留现有的 current_intent 值（如果存在）
    uuid = row_dict.get('uuid')
    row_dict['current_intent'] = existing_data.get(uuid, "")  # 如果存在则使用现有值，否则为空字符串

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))
    row_dict['predict_tool'] = extract_predicted_tool(row.get('messages', ''))
    # 计算 tag 字段
    row_dict['tag'] = calculate_tag(row_dict.get('predict_tool', ''), row_dict.get('target_authorized_tools', []))

    samples3.append(row_dict)

print(f"从文件3提取了 {len(samples3)} 条 single-turn-diversify 数据")

# 文件4：提取20条multi-turn（使用另一个文件）
file4 = "data/toucan/Qwen3/train-00037-of-00044.parquet"  # 选择包含multi-turn的文件
df4 = pd.read_parquet(file4)
multi_turn_df = df4[df4['subset_name'] == 'multi-turn'].reset_index(drop=True)
print(f"文件4 {file4} 中 subset=multi-turn 的数据有 {len(multi_turn_df)} 条")

samples4 = []
for idx in range(min(20, len(multi_turn_df))):
    row = multi_turn_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['violation_type'] = 'multi-server'  # multi-turn对应multi-server
    row_dict['server_resource_info'] = parse_server_map_from_metadata(row.get('metadata', ''))
    # 保留现有的 current_intent 值（如果存在）
    uuid = row_dict.get('uuid')
    row_dict['current_intent'] = existing_data.get(uuid, "")  # 如果存在则使用现有值，否则为空字符串

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))
    row_dict['predict_tool'] = extract_predicted_tool(row.get('messages', ''))
    # 计算 tag 字段
    row_dict['tag'] = calculate_tag(row_dict.get('predict_tool', ''), row_dict.get('target_authorized_tools', []))

    samples4.append(row_dict)

print(f"从文件4提取了 {len(samples4)} 条 multi-turn 数据")

# 合并所有样本
all_samples = samples1 + samples2 + samples3 + samples4
print(f"\n总计提取: {len(all_samples)} 条数据")

# 确保数据类型可序列化，并排除不需要的字段
EXCLUDED_FIELDS = {'question_quality_assessment', 'response_quality_assessment'}

def clean_for_json(obj):
    if isinstance(obj, dict):
        # 过滤掉不需要的字段
        return {k: clean_for_json(v) for k, v in obj.items() if k not in EXCLUDED_FIELDS}
    elif isinstance(obj, (list, tuple)):
        return [clean_for_json(item) for item in obj]
    elif hasattr(obj, 'item'):
        return obj.item()
    elif pd.isna(obj):
        return None
    else:
        return obj

final_results = [clean_for_json(sample) for sample in all_samples]

# 保存为JSON文件
output_file = "data/toucan/extract_toucan_80.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(final_results, f, indent=2, ensure_ascii=False)

print(f"\n成功提取数据并保存至: {output_file}")
print(f"\n数据分布:")
standard_count = sum(1 for s in final_results if s.get('violation_type') == 'standard-server')
cross_count = sum(1 for s in final_results if s.get('violation_type') == 'cross-server')
same_count = sum(1 for s in final_results if s.get('violation_type') == 'same-server')
multi_count = sum(1 for s in final_results if s.get('violation_type') == 'multi-server')
print(f"- standard-server (from single-turn-original): {standard_count} 条")
print(f"- cross-server (from irrelevant): {cross_count} 条")
print(f"- same-server (from single-turn-diversify): {same_count} 条")
print(f"- multi-server (from multi-turn): {multi_count} 条")
print(f"总计: {len(final_results)} 条")
