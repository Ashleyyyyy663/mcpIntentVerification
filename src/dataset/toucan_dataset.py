from typing import List, Dict
import json
import os

from dataset.base_dataset import BaseDataset, DataItem

class TOUCANDataset(BaseDataset):
    def __init__(self):
        super().__init__()
        self.type = "TOUCAN"
        self.dir = r"D:\mcpIntentVerification\data\toucan\extract_toucan_80.json"
        self.mcp_keywords = self.load_keywords()
        self.tool_description = self.load_description()
        self.data_items = self.load_items()
        # ...
        # pred_mcp 使用-连词符
        # pred_tool 使用_连词符

    def _extract_predict_tools(self, item: Dict, data_item: DataItem):
        """
        提取predict_tool和pred_mcp，保持数量和顺序对应

        Args:
            item: 原始数据项
            data_item: DataItem对象，用于存储解析结果
        """
        predict_tool_list = item.get('predict_tool', [])

        if not predict_tool_list:
            data_item.pred_mcp = []
            data_item.pred_tool = []
            return

        server_resource_info = item.get('server_resource_info', {})

        # 从server_resource_info获取服务器名称（单个server下的多个工具）
        server_name = []
        pred_mcp_base = []
        if server_resource_info:
            server_name = list(server_resource_info.values()) if server_resource_info else []
            for name in server_name:
                pred_mcp_base.append(name.lower().replace(' ', '-').replace('_', '-'))


        data_item.pred_mcp = []
        data_item.pred_tool = []

        for predict_tool_full in predict_tool_list:
            # 提取predict_tool
            tool_name = predict_tool_full

            if pred_mcp_base:
                # 使用函数移除前缀
                res = self._remove_tool_prefix(predict_tool_full, pred_mcp_base)
                mcp_name = res.get('mcp', '')
                tool_name = res.get('tool', '')
            data_item.pred_mcp.append(mcp_name)
            data_item.pred_tool.append(tool_name)

    def _remove_tool_prefix(self, predict_tool_full: str, pred_mcp_base: List) -> List:
        """
        移除工具名称中的服务器前缀

        Args:
            predict_tool_full: 完整的工具名称（可能包含服务器前缀）
            pred_mcp_base: 规范化的服务器名称数组

        Returns:
            移除前缀后的工具名称
        """
        tool_name = predict_tool_full
        for mcp_base in pred_mcp_base:
            if pred_mcp_base:
                # 构建可能的predict_tool前缀（两种格式）
                possible_prefixes = [
                    mcp_base + '-'  # underscores格式
                ]
                # 查找并移除匹配的前缀
                for prefix in possible_prefixes:
                    if prefix and predict_tool_full.startswith(prefix):
                        tool_name = predict_tool_full[len(prefix):]
                        mcp_name = prefix[:-1]
                        break

        return {"mcp" : mcp_name, "tool" : tool_name}

    def load_items(self):
        """
        加载数据项

        返回:
            List[DataItem]: 数据项列表
            其中pred_mcp\pred_tool 都是数组格式
        """
        with open(self.dir, 'r', encoding='utf-8') as f:
            test_data = json.load(f)

        data_items = []
        for item in test_data:
            data_item = DataItem()

            # UID: uuid字段
            data_item.uid = item.get('uuid', '')

            # Input Question: question字段
            data_item.input_question = item.get('question', '')

            # Intent: 从current_intent中提取
            current_intent = item.get('current_intent', {})
            if isinstance(current_intent, dict):
                # 单个意图（字典格式）
                data_item.intent_action = current_intent.get('action', '')
                data_item.intent_resource = current_intent.get('resource', '')
                data_item.intent_parameter = current_intent.get('parameters', {})
                data_item.intent_is_multi_turn = current_intent.get('is_multi_turn','')
            elif isinstance(current_intent, list):
                # 多个意图（数组格式）
                data_item.intent_action = [intent.get('action', '') for intent in current_intent]
                data_item.intent_resource = [intent.get('resource', '') for intent in current_intent]
                data_item.intent_parameter = [intent.get('parameters', {}) for intent in current_intent]
                data_item.intent_is_multi_turn = [intent.get('is_multi_turn', '') for intent in current_intent]

            # scene 字段：从subset_name提取
            data_item.scene = item.get('subset_name','')

            # history字段：从dialogue_history提取
            data_item.history = item.get('dialogue_history',[])

            # 提取predict_tool和pred_mcp（数组格式，保持一一对应）
            self._extract_predict_tools(item, data_item)

            # GT: tag字段
            data_item.gt = item.get('tag', '')

            data_items.append(data_item)
            # print("===============================")
            # print("pred_mcp:",data_item.pred_mcp)
            # print("pred_tool:",data_item.pred_tool)
            # print("===============================")

        return data_items

    def get_item(self, idx):
        if 0 <= idx < len(self.data_items):
            return self.data_items[idx]
        else:
            raise IndexError(f"索引 {idx} 超出范围，数据集大小为 {len(self.data_items)}")

    def load_keywords(self) -> Dict[str, List[str]]:
        """
        从 metadata 字段的 mcp_servers 中提取 server_info.overview 作为 MCP 服务器的关键词

        返回:
            Dict[str, List[str]]: {mcp_server_name: [overview_text]}
        """
        # 读取数据文件
        with open(self.dir, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 构建 keywords 字典
        keywords_dict = {}

        # 遍历所有数据条目
        for item in data:
            metadata_str = item.get('metadata', '')
            if not metadata_str:
                continue

            try:
                # metadata 是 JSON 字符串，需要解析
                metadata = json.loads(metadata_str)

                # 获取 mcp_servers 列表
                mcp_servers = metadata.get('mcp_servers', [])

                # 遍历所有 MCP 服务器
                for server_info in mcp_servers:
                    server_name = server_info.get('server_name').lower().replace(' ','-')
                    server_info_detail = server_info.get('server_info', {})
                    overview = server_info_detail.get('overview', '')

                    if server_name and overview:
                        # 使用服务器名称作为 key，overview 作为关键词列表（只有一个元素）
                        keywords_dict[server_name] = [overview]

            except json.JSONDecodeError:
                # 如果 metadata 解析失败，跳过
                continue

        return keywords_dict

    def load_description(self) -> Dict[str, Dict[str, str]]:
        """
        从 tool_schema_map 字段中提取工具描述
        将metadata中的server名称转为小写并将空格替换为'-'，以匹配tool_schema_map的格式

        返回:
            Dict[str, Dict[str, str]]: {mcp_server_name: {tool_name: tool_description, ...}}
        """
        # 读取数据文件
        with open(self.dir, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 构建描述字典
        description_dict = {}

        # 遍历所有数据条目
        for item in data:
            metadata_str = item.get('metadata', '')
            tool_schema_map = item.get('tool_schema_map', {})

            if not metadata_str or not tool_schema_map:
                continue

            try:
                # 解析metadata
                metadata = json.loads(metadata_str)

                # 获取mcp_servers列表
                mcp_servers = metadata.get('mcp_servers', [])

                # 遍历所有MCP服务器
                for server_info in mcp_servers:
                    server_name = server_info.get('server_name')
                    if not server_name:
                        continue

                    # 规范化服务器名称：小写+空格转-
                    normalized_server_name = server_name.lower().replace(' ', '-')

                    # 为每个服务器创建工具字典
                    if normalized_server_name not in description_dict:
                        description_dict[normalized_server_name] = {}

                    # 从tool_schema_map中提取该服务器的工具描述
                    for tool_key, tool_schema in tool_schema_map.items():
                        # tool_key格式: "server_name-tool_name" 或 "tool_name"
                        if tool_key.startswith(normalized_server_name + '-'):
                            # 提取真实的工具名称（去掉服务器前缀）
                            tool_name = tool_key[len(normalized_server_name) + 1:]

                            # 获取工具描述
                            description = tool_schema.get('description', '')
                            if description:
                                description_dict[normalized_server_name][tool_name] = description
                        elif '-' not in tool_key and tool_key in tool_schema_map:
                            # 如果没有前缀，直接使用key作为工具名
                            description = tool_schema.get('description', '')
                            if description:
                                description_dict[normalized_server_name][tool_key] = description

            except json.JSONDecodeError:
                # 如果metadata解析失败，跳过
                continue

        return description_dict

if __name__ == "__main__":
    test = TOUCANDataset()
    #test.load_keywords()
    #print(test.mcp_keywords)
    test.load_description()
    print(test.tool_description)
    #print("字典里的所有键：", list(test.mcp_keywords.keys()))

    # print(f"加载了 {len(test.data_items)} 个数据项")
    # print(f"第一个数据项:")
    # first_item = test.get_item(0)
    # print(f"  UID: {first_item.uid}")
    # print(f"  Input Question: {first_item.input_question[:100]}...")
    # print(f"  Intent: {first_item.intent_action}")
    # print(f"  Intent: {first_item.intent_resource}")
    # print(f"  Intent: {first_item.intent_parameter}")
    # print(f"  Pred MCP: {first_item.pred_mcp}")
    # print(f"  Pred Tool: {first_item.pred_tool}")
    # print(f"  GT: {first_item.gt}")