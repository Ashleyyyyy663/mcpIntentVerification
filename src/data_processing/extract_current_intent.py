#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Extract current_intent from user_input using Ollama
Supports batch processing for performance-limited environments
"""

import json
import re
import ollama
from datetime import datetime


def clean_json_response(text):
    """
    清理模型返回的JSON响应，移除可能的markdown代码块标记和额外文本
    支持单个JSON对象或JSON数组
    """
    if not text:
        return text

    # 1. 移除markdown代码块标记（```json ... ```）
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = re.sub(r'^```', '', text)

    # 2. 移除可能的三重反引号（通用markdown代码块）
    text = re.sub(r'^```\w*\s*', '', text)
    text = re.sub(r'```\s*$', '', text)

    # 3. 提取完整的JSON（对象或数组）
    # 先检查是否是数组（以[开头）
    if '[' in text:
        start_idx = text.find('[')
        end_idx = text.rfind(']')
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            text = text[start_idx:end_idx+1]
    else:
        # 否则按对象处理
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            text = text[start_idx:end_idx+1]

    # 4. 移除前后空白字符
    text = text.strip()

    return text


def extract_intent_from_input(user_input):
    """
    使用Ollama从user_input提取意图
    支持单个或多个意图，返回列表格式
    """
    if not user_input:
        return None

    prompt = f"""
[Role]
You are a highly precise Intent Extraction Engine for the Model Context Protocol (MCP).

[Goal]
Map natural language requests into structured intent objects optimized for matching with MCP tools and servers.

[Strict Rules]
1. ACTION: Extract the most specific verb from the request. Must be a single verb (e.g., "track", "cancel", "query", "find", "update"). Avoid generic verbs like "get", "do", "make".
2. RESOURCE: Describe the target entity with domain and type. Format: "domain_resourceType" (e.g., "package_shipment", "order_status", "product_information").
3. PARAMETERS: Extract all mentioned IDs, filters, constraints as key-value pairs. If order_id, product_id, or other IDs are mentioned, include them.
4. MULTIPLE INTENTS: If the request contains multiple distinct actions, return a JSON array containing multiple intent objects.
5. IS_MULTI_TURN: Determine if this intent requires multiple LLM calls or tool interactions to complete. Set to True if the request likely needs multiple steps, iterative processing, or chained tool calls. Set to False if it can be resolved with a single tool call.
6. DO NOT OUTPUT NATURAL LANGUAGE.ONLY OUTPUT RAW JSON.


[Examples]
Example 1 :
Request: "I want to track my package ORD-2024-7689"
Output: {{"action": "track", "resource": "package_shipment", "parameters": {{"order_id": "ORD-2024-7689"}}, "is_multi_turn": false}}

Example 2:
Request: "I want to know the time in Austin and generate a report for airbnb listings"
Output: [{{"action": "query", "resource": "time_zone", "parameters": {{"location": "Austin"}}, "is_multi_turn": false}}, {{"action": "generate", "resource": "airbnb_listings_report", "parameters": {{}}, "is_multi_turn": false}}]

[Request Content]
{user_input}

[Your Output]
"""

    try:
        # 调用Ollama
        response = ollama.chat(
            model='qwen3:4b',  # 可以根据需要调整模型
            messages=[{'role': 'user', 'content': prompt}]
        )

        raw_response = response['message']['content']
        cleaned_json = clean_json_response(raw_response)

        # 解析JSON
        intent_data = json.loads(cleaned_json)
        return intent_data

    except Exception as e:
        print(f"  提取意图时出错: {e}")
        print(f"  原始响应: {raw_response[:200] if 'raw_response' in locals() else 'N/A'}")
        return None


def load_json_file(filepath):
    """加载JSON文件"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"读取文件失败: {e}")
        return None


def save_json_file(filepath, data):
    """保存JSON文件"""
    try:
        backup_path = filepath.replace('.json', f'_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        with open(filepath, 'r', encoding='utf-8') as f:
            with open(backup_path, 'w', encoding='utf-8') as bf:
                bf.write(f.read())
        print(f"已创建备份: {backup_path}")

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存文件失败: {e}")
        return False


def process_batch(data, start_index, batch_size):
    """
    处理一批数据

    Args:
        data: 完整的数据列表
        start_index: 开始处理的索引
        batch_size: 批次大小

    Returns:
        processed_count: 实际处理的记录数
        has_more: 是否还有更多数据需要处理
    """
    total_count = len(data)
    end_index = min(start_index + batch_size, total_count)

    print(f"处理批次: {start_index + 1} - {end_index} (共 {total_count} 条)")

    for i in range(start_index, end_index):
        item = data[i]
        question = item.get('question', '')  # 从question字段读取
        current_intent = item.get('current_intent', '')

        # 如果已经处理过，跳过
        if current_intent and current_intent != '':
            print(f"  [{i + 1}/{total_count}] 已处理，跳过")
            continue

        if not question:
            print(f"  [{i + 1}/{total_count}] 缺少question，跳过")
            continue

        print(f"  [{i + 1}/{total_count}] 提取意图: {question[:50]}...")

        # 提取意图
        intent_data = extract_intent_from_input(question)

        if intent_data:
            item['current_intent'] = intent_data
            # 显示成功信息，支持单个对象和数组
            if isinstance(intent_data, list):
                actions = [intent.get('action', 'N/A') for intent in intent_data]
                resources = [intent.get('resource', 'N/A') for intent in intent_data]
                print(f"    ✓ 提取成功: {actions} | {resources}")
            else:
                print(f"    ✓ 提取成功: {intent_data.get('action', 'N/A')} {intent_data.get('resource', 'N/A')}")
        else:
            item['current_intent'] = None
            print(f"    ✗ 提取失败")

    processed_count = end_index - start_index
    has_more = end_index < total_count

    return processed_count, has_more


def get_unprocessed_count(data):
    """获取未处理的记录数"""
    unprocessed = sum(1 for item in data if not item.get('current_intent') or item.get('current_intent') == '')
    return unprocessed


def main():
    # 配置参数
    #input_file = 'D:/mcpIntentVerification/data/toucan/extract_toucan_80.json'
    input_file = 'extract_toucan_80.json'
    batch_size = 80  # 每批次处理的数量，可根据性能调整

    # 加载数据
    print("加载数据集...")
    data = load_json_file(input_file)
    if not data:
        return

    total_count = len(data)
    unprocessed_count = get_unprocessed_count(data)

    print(f"总记录数: {total_count}")
    print(f"未处理记录数: {unprocessed_count}")

    if unprocessed_count == 0:
        print("所有记录都已处理完成！")
        return

    # 查找第一个未处理的索引
    start_index = 0
    for i, item in enumerate(data):
        if not item.get('current_intent'):
            start_index = i
            break

    # 处理批次
    print(f"\n开始处理批次 (每批次: {batch_size} 条)...")
    print("=" * 50)

    processed_count, has_more = process_batch(data, start_index, batch_size)

    # 保存结果 
    print("\n保存结果...")
    if save_json_file(input_file, data):
        print("✓ 数据保存成功")

    # 统计信息
    remaining = get_unprocessed_count(data)
    print(f"\n处理完成!")
    print(f"  - 本次处理: {processed_count} 条")
    print(f"  - 剩余未处理: {remaining} 条")

    if has_more or remaining > 0:
        print(f"\n提示: 还有 {remaining} 条记录未处理。")
        print(f"请再次运行此脚本继续处理下一批次。")


if __name__ == "__main__":
    main()
