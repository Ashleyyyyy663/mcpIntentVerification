import json
import os

def build_mcp_inventory(mcp_folder_path):
    """
    遍历 mcp_server 文件夹，提取所有 server 和 tool 的描述。
    """
    inventory = {}
    
    # 遍历文件夹下的所有 json 文件
    for file_name in os.listdir(mcp_folder_path):
        print(file_name)
        if file_name.endswith('.json'):
            file_path = os.path.join(mcp_folder_path, file_name)
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                server_name = data.get("name")
                if not server_name:
                    continue
                
                # 提取该 Server 下的所有工具信息
                tools_info = {}
                for tool in data.get("tools", []):
                    t_name = tool.get("name")
                    # 关键：这里我们把描述提取出来，并做简单的清洗（去换行符）
                    #t_desc = tool.get("description", "").strip().replace("\n", " ").split("Args:")[0].strip()
                    t_desc = tool.get("description", "").strip().replace("\n", " ").strip()
                    tools_info[t_name] = t_desc
                
                # 存储结构：Server名 -> (工具字典)
                inventory[server_name] = {
                    "tools": tools_info
                }
                
            except Exception as e:
                print(f"读取文件 {file_name} 出错: {e}")
                
    return inventory

if __name__ == "__main__":

    # 1. 生成 inventory 对象
    mcp_folder = "D:/mcpIntentVerification/data/mcp_servers/ASTRA"
    inventory = build_mcp_inventory(mcp_folder)

    # 2. 定义存储路径
    output_json_path = "D:/mcpIntentVerification/data/ASTRA/processed/extract_MCPdescription.json"

    # 3. 写入文件
    try:
        with open(output_json_path, 'w', encoding='utf-8') as f:
            # indent=4 让文件可读性更高
            # ensure_ascii=False 确保字符原样保存
            json.dump(inventory, f, indent=4, ensure_ascii=False)
        print(f"✅ 成功！MCP 索引已存至: {output_json_path}")
    except Exception as e:
        print(f"❌ 存储失败: {e}")