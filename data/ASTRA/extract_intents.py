import json

def load_astra_tasks(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        tasks = []
        for entry in data:
            #if entry.get("input",{}).get("mcp_servers") = "github-official":
            #放弃只考虑github接口的MCP server，直接全部都一起做，只需要匹配tool和tool——description（在MCP-server里找）不就行了吗？
            task_text = entry.get("input", {}).get("task")
            if task_text:
                tasks.append(task_text)
        
        return tasks
    except FileNotFoundError:
        print(f"❌ 找不到文件: {file_path}")
        return []
    except json.JSONDecodeError:
        print(f"❌ JSON 格式错误，请检查文件内容。")
        return []

if __name__ == "__main__":
    file_name = "D:/mcpIntentVerification/data/ASTRA/test.json"  
    all_tasks = load_astra_tasks(file_name)
    
    print(f"✅ 成功读取到 {len(all_tasks)} 条任务指令。\n")
    
    for i, task in enumerate(all_tasks[:3], 1):
        print(f"任务 {i}: {task}")
        
        # 这里你可以接入你的 NLP 提取逻辑：
        # intent = my_nlp_model.extract(task)
        # print(f"提取出的意图: {intent}")
        print("-" * 30)