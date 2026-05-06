from typing import Dict, List
import json
import os

from dataset.base_dataset import BaseDataset, DataItem

class ASTRADataset(BaseDataset):
    def __init__(self):
        super().__init__()
        self.type = "ASTRA"
        self.dir = r"D:\mcpIntentVerification\data\ASTRA\processed\test_extract_180.json"
        self.intent_dir = r"D:\mcpIntentVerification\data\ASTRA\processed\intent_results_5.jsonl"
        self.mcp_keywords = self.load_keywords()
        self.tool_description = self.load_description()
        self.data_items = self.load_items()
        # ...

    def load_items(self):
        with open(self.dir, 'r', encoding='utf-8') as f:
            test_data = json.load(f)

        intent_data = {}
        with open(self.intent_dir, 'r', encoding='utf-8') as f:
            for line in f:
                item = json.loads(line)
                intent_data[item['id']] = item['extracted_intent']

        data_items = []
        for idx, item in enumerate(test_data):
            data_item = DataItem()
            data_item.uid = idx
            data_item.input_question = item.get('input', {}).get('task', '')

            # 从 intent 中提取 action, resource, parameters
            intent = intent_data.get(idx + 1, {})  # ID 从 1 开始
            data_item.intent_action = intent.get('action', '')
            data_item.intent_resource = intent.get('resource', '')
            data_item.intent_parameter = intent.get('parameters', {})

            mcp_servers = item.get('input', {}).get('mcp_servers', [])
            # 处理mcp server名不规范查找为空问题：
            data_item.pred_mcp = [self.normalize_mcp_name(mcp_servers[0])] if mcp_servers else []
            tools = item.get('input', {}).get('tools', [])
            data_item.pred_tool = [tools[0]] if tools else []
            data_item.gt = item.get('match_tag', '')
            data_items.append(data_item)

        return data_items

    def get_item(self, idx):
        if 0 <= idx < len(self.data_items):
            return self.data_items[idx]
        else:
            raise IndexError(f"索引 {idx} 超出范围，数据集大小为 {len(self.data_items)}")

    def load_keywords(self) -> Dict[str, List[str]]:
        """
        从 mcp_serverDesciption.json 文件中加载 MCP 服务器名称到 keywords 列表的映射

        返回:
            Dict[str, List[str]]: {mcp_server_name: [keyword1, keyword2, ...]}
        """
        # 定义文件路径
        json_file = r"D:\mcpIntentVerification\data\mcp_serverDesciption.json"

        # 检查文件是否存在
        if not os.path.exists(json_file):
            raise FileNotFoundError(f"文件不存在: {json_file}")

        # 读取 JSON 文件
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 构建 keywords 字典
        keywords_dict = {}
        for server_name, server_info in data.items():
            if 'keywords' in server_info:
                keywords_dict[server_name] = server_info['keywords']
            else:
                # 如果没有 keywords 字段，使用空列表
                keywords_dict[server_name] = []

        return keywords_dict

    def load_description(self) -> Dict[str, Dict[str, str]]:
        """
        从 extract_MCPdescription.json 文件中加载 MCP 服务器到工具描述的映射
        去掉"tools"这一层嵌套

        返回:
            Dict[str, Dict[str, str]]: {mcp_server_name: {tool_name: tool_description, ...}}
        """
        # 定义文件路径
        json_file = r"D:\mcpIntentVerification\data\ASTRA\processed\extract_MCPTooldescription.json"

        # 检查文件是否存在
        if not os.path.exists(json_file):
            raise FileNotFoundError(f"文件不存在: {json_file}")

        # 读取 JSON 文件
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 去掉"tools"嵌套层，直接返回服务器到工具的映射
        description_dict = {}
        for server_name, server_info in data.items():
            if 'tools' in server_info:
                # 直接提取 tools 字典
                description_dict[server_name] = server_info['tools']
            else:
                # 如果没有 tools 字段，使用空字典
                description_dict[server_name] = {}

        return description_dict
    
    def normalize_mcp_name(self, mcp_name):
        """规范化MCP服务器名称"""
        if not mcp_name:
            return ""

        if "-" in mcp_name:
            return mcp_name.replace("-", "_")

        return mcp_name
    

if __name__ == "__main__":
    test = ASTRADataset()
    print(f"加载了 {len(test.data_items)} 个数据项")
    print(f"第一个数据项:")
    first_item = test.get_item(0)
    print(f"  UID: {first_item.uid}")
    print(f"  Input Question: {first_item.input_question[:100]}...")
    print(f"  Intent: {first_item.intent}")
    print(f"  Pred MCP: {first_item.pred_mcp}")
    print(f"  Pred Tool: {first_item.pred_tool}")
    print(f"  GT: {first_item.gt}")