import os
import json


def extract_parameters(input_schema):
    """
    从 inputSchema 中提取参数
    """
    if not input_schema or "properties" not in input_schema:
        return ""

    properties = input_schema.get("properties", {})
    required_fields = input_schema.get("required", [])

    params = []

    for field_name, field_info in properties.items():
        desc = field_info.get("description", "").strip().replace("\n", " ")
        field_type = field_info.get("type", "unknown")

        # 标记必填参数（更有用）
        if field_name in required_fields:
            params.append(f"{field_name}* [{field_type}] ({desc})")
        else:
            params.append(f"{field_name} [{field_type}] ({desc})")

    return "Parameters: " + "; ".join(params) if params else ""


def extract_tools_from_server(server):
    """
    ✅ 和你之前 inventory 写法一致：单独拆一个函数
    """
    tools_info = {}

    for tool in server.get("tools", []):
        t_name = tool.get("name")
        if not t_name:
            continue

        input_schema = tool.get("inputSchema", {})

        param_str = extract_parameters(input_schema)

        tools_info[t_name] = param_str

    return tools_info


def process_mcp_file(file_path):
    """
    ✅ 支持两种结构（这是你之前代码缺的关键）
    """
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    result = {}

    # ✅ 情况1：标准结构
    if "name" in data and "tools" in data:
        server_name = data.get("name")
        if server_name:
            result[server_name] = extract_tools_from_server(data)

    # ✅ 情况2：嵌套 servers（很多 ASTRA 数据是这种）
    elif "servers" in data:
        for server in data["servers"]:
            server_name = server.get("name")
            if not server_name:
                continue

            result[server_name] = extract_tools_from_server(server)

    else:
        print(f"⚠️ 未识别结构: {file_path}")

    return result


def build_extract_schema(input_dir, output_file):
    final_result = {}

    files = os.listdir(input_dir)
    print("📂 文件列表:", files)

    for filename in files:
        if not filename.endswith(".json"):
            continue

        file_path = os.path.join(input_dir, filename)

        try:
            file_result = process_mcp_file(file_path)

            # ✅ 合并多个 server（关键！你原来是覆盖的）
            final_result.update(file_result)

        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_result, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Done! Output saved to {output_file}")
    print(f"📊 共提取 server 数量: {len(final_result)}")


if __name__ == "__main__":
    input_dir = "D:/mcpIntentVerification/data/mcp_servers/ASTRA"
    output_file = "D:/mcpIntentVerification/data/ASTRA/processed/extract_MCPinputSchema.json"

    build_extract_schema(input_dir, output_file)