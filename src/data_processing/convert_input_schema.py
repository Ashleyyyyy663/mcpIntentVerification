"""
Schema转换脚本：将文本描述的schema转换为标准JSON Schema格式
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple, Any


class SchemaConverter:
    """转换schema格式为标准的JSON Schema"""

    def __init__(self):
        # 类型映射（处理常见的类型描述）
        self.type_mapping = {
            "string": "string",
            "str": "string",
            "number": "number",
            "num": "number",
            "integer": "integer",
            "int": "integer",
            "boolean": "boolean",
            "bool": "boolean",
            "array": "array",
            "arr": "array",
            "object": "object",
            "obj": "object"
        }

    def parse_parameter_line(self, param_line: str) -> Dict[str, Any]:
        """
        解析单行参数描述

        支持的格式：
        - user_identifier* [string] (描述)
        - user_identifier [string] (描述)
        - user_identifier* [string] - 描述
        - user_identifier: string - 描述

        返回：
        {
            "name": "user_identifier",
            "type": "string",
            "description": "...",
            "required": True
        }
        """
        result = {
            "name": "",
            "type": "string",
            "description": "",
            "required": False
        }

        # 移除首尾空白
        param_line = param_line.strip()
        if not param_line:
            return result

        # 模式1: user_identifier* [string] (描述)
        # 模式2: user_identifier* [string] - 描述
        # 使用 balance parentheses for description instead of simple ([^)]+)
        pattern1 = r'^([\w_\-]+)(\*?)\s+\[([^\]]+)\]\s*(?:\(([^()]*(?:\([^()]*\)[^()]*)*)\)|\-\s*(.+))$'
        match1 = re.match(pattern1, param_line)
        if match1:
            name, required, type_str, desc1, desc2 = match1.groups()
            result["name"] = name
            result["required"] = (required == '*')
            result["type"] = self.type_mapping.get(type_str.lower().strip(), "string")
            result["description"] = desc1 or desc2 or ""
            return result

        # 模式3: user_identifier* [string]
        pattern2 = r'^([\w_\-]+)(\*?)\s+\[([^\]]+)\]$'
        match2 = re.match(pattern2, param_line)
        if match2:
            name, required, type_str = match2.groups()
            result["name"] = name
            result["required"] = (required == '*')
            result["type"] = self.type_mapping.get(type_str.lower().strip(), "string")
            return result

        # 模式4: user_identifier: string (描述)
        pattern3 = r'^([\w_\-]+):\s*([^\s\(]+)(?:\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\))?$'
        match3 = re.match(pattern3, param_line)
        if match3:
            name, type_str, desc = match3.groups()
            result["name"] = name
            result["type"] = self.type_mapping.get(type_str.lower().strip(), "string")
            result["description"] = desc or ""
            return result

        # 模式5: 纯参数名
        pattern4 = r'^([\w_\-]+)(\*?)$'
        match4 = re.match(pattern4, param_line)
        if match4:
            name, required = match4.groups()
            result["name"] = name
            result["required"] = (required == '*')
            return result

        # 如果都不匹配，返回原始字符串作为描述
        result["description"] = param_line
        return result

    def parse_parameters_from_description(self, description: str) -> Tuple[List[Dict], str]:
        """
        从描述文本中解析参数

        格式示例：
        "Parameters: user_identifier* [string] (描述), project_key [string] (描述)"
        "Parameters: user_identifier [string] - 描述"

        返回: (参数列表, 基础描述)
        """
        params = []
        base_description = description

        # 模式1: Parameters: param1 (desc), param2 (desc)
        if description.startswith("Parameters:"):
            # 提取基础描述（在Parameters:之前的内容）
            parts = description.split("Parameters:", 1)
            if len(parts) == 2:
                base_description = parts[0].strip()
                params_text = parts[1].strip()

                # 分割多个参数（支持逗号或分号分隔）
                param_lines = []
                current_param = ""
                paren_count = 0
                brace_count = 0

                for char in params_text:
                    if char == '(':
                        paren_count += 1
                    elif char == ')':
                        paren_count -= 1
                    elif char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                    elif char in [',', ';'] and paren_count == 0 and brace_count == 0:
                        # 在顶层逗号或分号处分割
                        if current_param.strip():
                            param_lines.append(current_param.strip())
                        current_param = ""
                        continue

                    current_param += char

                # 添加最后一个参数
                if current_param.strip():
                    param_lines.append(current_param.strip())

                # 解析每个参数
                for param_line in param_lines:
                    param_info = self.parse_parameter_line(param_line)
                    if param_info["name"] or param_info["description"]:
                        params.append(param_info)

        # 模式2：直接包含方括号的单个参数
        elif '[' in description and ']' in description:
            param_info = self.parse_parameter_line(description)
            if param_info["name"] or param_info["description"]:
                params = [param_info]

        # 模式3：没有明确参数格式，返回空列表
        else:
            params = []

        return params, base_description

    def convert_server_schema(self, server_name: str, server_schema: Any) -> Dict:
        """
        转换单个服务器的schema

        Args:
            server_name: 服务器名称
            server_schema: 原始schema（可能是字符串或字典）

        Returns:
            标准格式的schema
        """
        converted_tools = {}

        if isinstance(server_schema, dict):
            # 已经是字典格式
            for tool_name, tool_data in server_schema.items():
                converted_tools[tool_name] = self.convert_tool_schema(tool_name, tool_data)
        elif isinstance(server_schema, str):
            # 可能是工具列表字符串
            pass
        else:
            print(f"⚠️  无法识别的schema格式: {type(server_schema)}")

        return {"tools": converted_tools}

    def convert_tool_schema(self, tool_name: str, tool_data: Any) -> Dict:
        """
        转换单个工具的schema

        Args:
            tool_name: 工具名称
            tool_data: 工具数据（可能是字符串、字典或列表）

        Returns:
            标准格式的工具schema
        """
        if isinstance(tool_data, dict):
            # 已经是标准格式
            return tool_dict
        elif isinstance(tool_data, list) and len(tool_data) > 0:
            # 格式: [描述, 其他信息...]
            description = tool_data[0]
            params, base_desc = self.parse_parameters_from_description(description)

            return {
                "description": base_desc or description,
                "input_schema": self.build_input_schema(params)
            }
        elif isinstance(tool_data, str):
            # 纯文本描述
            params, description = self.parse_parameters_from_description(tool_data)

            return {
                "description": description or tool_data,
                "input_schema": self.build_input_schema(params)
            }
        else:
            # 未知格式，返回原始数据
            return {"description": str(tool_data)}

    def build_input_schema(self, parameters: List[Dict]) -> Dict:
        """
        构建input_schema

        Args:
            parameters: 参数列表

        Returns:
            input_schema字典
        """
        if not parameters:
            return {
                "type": "object",
                "properties": {},
                "required": []
            }

        properties = {}
        required = []

        for param in parameters:
            name = param.get("name")
            if not name:
                continue

            properties[name] = {
                "type": param.get("type", "string"),
                "description": param.get("description", "")
            }

            if param.get("required", False):
                required.append(name)

        return {
            "type": "object",
            "properties": properties,
            "required": required
        }

    def convert_file(self, input_file: str, output_file: str):
        """
        转换整个schema文件

        Args:
            input_file: 输入文件路径
            output_file: 输出文件路径
        """
        print(f"读取输入文件: {input_file}")

        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"[ERR] 读取文件失败: {e}")
            return

        print(f"\n转换schema...")
        converted_data = {}
        total_tools = 0

        if isinstance(data, dict):
            for server_name, server_schema in data.items():
                print(f"\n  转换服务器: {server_name}")
                converted_server = self.convert_server_schema(server_name, server_schema)

                # 统计工具数量
                tools = converted_server.get("tools", {})
                tool_count = len(tools)
                total_tools += tool_count

                print(f"    转换了 {tool_count} 个工具")
                if tool_count > 0:
                    print(f"    示例: {list(tools.keys())[:3]}")

                converted_data[server_name] = converted_server
        else:
            print(f"[ERR] 数据格式错误，期望字典格式，得到: {type(data)}")
            return

        print(f"\n{'='*60}")
        print(f"转换完成！")
        print(f"服务器数量: {len(converted_data)}")
        print(f"工具总数: {total_tools}")
        print(f"{'='*60}")

        # 保存结果
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(converted_data, f, indent=2, ensure_ascii=False)

        print(f"\n[OK] 结果已保存至: {output_file}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='转换schema格式为JSON Schema标准')
    parser.add_argument('--input', required=True, help='输入schema文件路径')
    parser.add_argument('--output', required=True, help='输出文件路径')

    args = parser.parse_args()

    converter = SchemaConverter()
    converter.convert_file(args.input, args.output)


if __name__ == "__main__":
    main()
