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
            prompt = f"""You are an intention extraction expert. Please extract the intention from the following task and strictly output it in JSON format below.
                    Do not output any introductory or explanatory text. Just return the JSON object.
                    Task content:{task_text}
                    Format:
                    {{"action": "verb", "resource": "noun", "parameters": "key parameters"}}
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
    process_tasks("D:/mcpIntentVerification/data/ASTRA/test.json", "D:/mcpIntentVerification/data/ASTRA/intent_results.jsonl",start=5, count=10)