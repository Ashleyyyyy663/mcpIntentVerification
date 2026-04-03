import ollama
import json

# response = ollama.chat(
#     model="qwen3:4b",
#     messages=[
#         {"role": "user", "content": "Summarize the theory of evolution. /think"}
#     ]
# )
# print(response["message"]["content"])

def process_tasks(file_path, output_file, start, count):
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 一次取10条
    end = start + count
    tasks_to_process = data[start:end]
    
    with open(output_file, 'a', encoding='utf-8') as f_out:
        for i, entry in enumerate(tasks_to_process, 1):
            task_text = entry.get("input", {}).get("task")
            if not task_text: continue
            
            # 构造结构化 Prompt
            prompt = f"""
                [Role]
                You are a highly precise Intent Extraction Engine for the Model Context Protocol (MCP). Your goal is to map natural language tasks into structured API-ready intent objects.

                [Instruction]
                Extract the core intention from the Task Content below. Focus on the primary action and the specific resource target. 

                [Strict Rules]
                1. ACTION: Must be a singular, lowercase verb representing the operation (e.g., "create", "list", "get", "update", "delete", "verify").
                2. RESOURCE: Must be the specific entity type being acted upon (e.g., "pull_request", "repository", "stock_price", "financial_statement").
                3. PARAMETERS: Extract all constraints, IDs, and filters as a flat JSON dictionary. If a specific value (like a PR # or Ticker) is mentioned, capture it.
                4. GRANULARITY: If the task contains multiple steps, extract the *initial triggering intent* that starts the workflow.

                [Task Content]
                {task_text}

                [Output Format]
                Output ONLY a raw jsonl object. No preamble, no markdown blocks, no explanations.
                {{"action": "string", "resource": "string", "parameters": {{"key": "value"}}}}00
                """
            
            # 调用 Qwen
            try:
                response = ollama.chat(model='qwen3', messages=[{'role': 'user', 'content': prompt}])
                intent_json = response['message']['content']
                
                # 记录结果
                result_entry = {
                    "id": i + start,
                    "extracted_intent": json.loads(intent_json),# 存储结构化结果
                    "original_task": task_text
                }
                
                f_out.write(json.dumps(result_entry, ensure_ascii=False) + "\n")
                print(f"✅ 第 {i + start} 条处理完成")
                
            except Exception as e:
                print(f"❌ 第 {i + start } 条出错: {e}")

if __name__ == "__main__":
    #process_tasks("D:/mcpIntentVerification/data/ASTRA/test.json", "D:/mcpIntentVerification/data/ASTRA/intent_results.jsonl",start=5, count=10)
    process_tasks("D:/mcpIntentVerification/data/ASTRA/processed/test_extract.json", "D:/mcpIntentVerification/data/ASTRA/processed/intent_results_2.jsonl",start=20, count=10)