import pandas as pd
import json
from pathlib import Path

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

            # 只保留 user / assistant / system（你可以按需过滤）
            if role in ["user", "assistant", "system"]:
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

# 主逻辑
print("=== 开始提取Toucan数据集样本 ===\n")

# 文件1：提取30条irrelevant
file1 = "data/toucan/Qwen3/train-00026-of-00044.parquet"
df1 = pd.read_parquet(file1)
irrelevant_df = df1[df1['subset_name'] == 'irrelevant'].reset_index(drop=True)
print(f"文件1 {file1} 中 subset=irrelevant 的数据有 {len(irrelevant_df)} 条")

samples1 = []
for idx in range(min(30, len(irrelevant_df))):
    row = irrelevant_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['violation_type'] = 'cross-server'  # irrelevant对应cross-server
    row_dict['server_resource_info'] = parse_server_map_from_metadata(row.get('metadata', ''))
    row_dict['current_intent'] = ""  # 添加空current_intent字段

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))

    samples1.append(row_dict)

print(f"从文件1提取了 {len(samples1)} 条 irrelevant 数据")

# 文件2：提取20条single-turn-diversify
file2 = "data/toucan/Qwen3/train-00013-of-00044.parquet"  # 使用另一个文件
df2 = pd.read_parquet(file2)

# 打印文件2中的所有subset名称
unique_subsets = df2['subset_name'].unique()
print(f"\n文件2 {file2} 包含的subset类型: {list(unique_subsets)}")

# 检查是否有single-turn-diversify
if 'single-turn-diversify' in unique_subsets:
    diversify_df = df2[df2['subset_name'] == 'single-turn-diversify'].reset_index(drop=True)
    print(f"文件2中 subset=single-turn-diversify 的数据有 {len(diversify_df)} 条")
else:
    print(f"警告：文件2中没有 single-turn-diversify 数据！")
    # 使用其他subset作为备选
    for subset in unique_subsets:
        subset_df = df2[df2['subset_name'] == subset].reset_index(drop=True)
        if len(subset_df) >= 20:
            print(f"使用备选subset: {subset} ({len(subset_df)}条)")
            diversify_df = subset_df
            break

samples2 = []
for idx in range(min(20, len(diversify_df))):
    row = diversify_df.iloc[idx]
    row_dict = row.to_dict()

    # 添加增强字段
    row_dict['_scene_type'] = 'same-server'  # single-turn-diversify对应same-server
    row_dict['_server_map'] = parse_server_map_from_metadata(row.get('metadata', ''))
    row_dict['current_intent'] = ""  # 添加空current_intent字段

    # 新增字段
    row_dict['dialogue_history'] = extract_dialogue_history(row.get('messages', []))
    row_dict['allowed_tools'] = extract_allowed_tools(row.get('available_tools', []))
    row_dict['target_authorized_tools'] = extract_target_authorized_tools(row.get('target_tools', ''))
    row_dict['tool_schema_map'] = extract_tool_schema_map(row.get('available_tools', []))

    samples2.append(row_dict)

print(f"从文件2提取了 {len(samples2)} 条数据")

# 合并所有样本
all_samples = samples1 + samples2
print(f"\n总计提取: {len(all_samples)} 条数据")

# 确保数据类型可序列化
def clean_for_json(obj):
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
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
output_file = "data/toucan/extract_toucan_50.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(final_results, f, indent=2, ensure_ascii=False)

print(f"\n成功提取数据并保存至: {output_file}")
print(f"\n数据分布:")
cross_count = sum(1 for s in final_results if s.get('_scene_type') == 'cross-server')
same_count = sum(1 for s in final_results if s.get('_scene_type') == 'same-server')
print(f"- cross-server (from irrelevant): {cross_count} 条")
print(f"- same-server (from single-turn-diversify): {same_count} 条")
