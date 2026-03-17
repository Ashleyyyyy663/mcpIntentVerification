import json
import numpy as np
from gensim.models import Word2Vec
from sklearn.metrics.pairwise import cosine_similarity
import json

# 1. 加载预训练模型
# 如果没有模型，可以使用 gensim.downloader 下载轻量级的 'glove-wiki-gigaword-50'
import gensim.downloader as api
model = api.load("glove-wiki-gigaword-50") 

def get_vector(text):
    """将短语转化为向量（处理多词短语时取平均值）"""
    words = text.replace('_', ' ').replace('-', ' ').split()
    vectors = [model[w] for w in words if w in model]
    return np.mean(vectors, axis=0) if vectors else np.zeros(model.vector_size)

def validate_intents(results_file, test_file, log_output_file, threshold=0.5):
    # 1. 加载数据
    with open(results_file, 'r', encoding='utf-8') as f:
        llm_results = [json.loads(line) for line in f]
    with open(test_file, 'r', encoding='utf-8') as f:
        ground_truth = json.load(f)

    print(f"{'ID':<5} | {'MCP_Sim':<8} | {'Tool_Sim':<8} | {'Tag':<10}")
    print("-" * 45)

    with open(log_output_file, 'w', encoding='utf-8') as f_out:
        for i, res in enumerate(llm_results):
            # --- A. 提取预测侧语义 ---
            intent = res.get('extracted_intent', {})
            pred_action = intent.get('action', '')    # 对应 Tool
            pred_resource = intent.get('resource', '') # 对应 MCP Server

            # --- B. 提取标签侧语义 (从 ground_truth 取) ---
            gt_data = ground_truth[i].get('input', {})
            gt_tool = gt_data.get('tools', [""])[0]
            gt_mcp = gt_data.get('mcp_servers', [""])[0]

            # --- C. 分别计算相似度 ---
            # 计算 MCP 的相似度
            v_pred_mcp = get_vector(pred_resource)
            v_gt_mcp = get_vector(gt_mcp)
            sim_mcp = cosine_similarity([v_pred_mcp], [v_gt_mcp])[0][0] if np.any(v_pred_mcp) and np.any(v_gt_mcp) else 0.0

            # 计算 Tool 的相似度
            v_pred_tool = get_vector(pred_action)
            v_gt_tool = get_vector(gt_tool)
            sim_tool = cosine_similarity([v_pred_tool], [v_gt_tool])[0][0] if np.any(v_pred_tool) and np.any(v_gt_tool) else 0.0

            # --- D. 三分类逻辑判定 ---
            if sim_mcp >= threshold and sim_tool >= threshold:
                tag = "correct"  # 双对
            elif sim_mcp >= threshold and sim_tool < threshold:
                tag = "wrong"    # Server对，Tool错
            else:
                tag = "null"     # 只要Server错了，或者都错，归为null

            # --- E. 实时打印和追加保存 ---
            print(f"{res['id']:<5} | {sim_mcp:.4f} | {sim_tool:.4f} | {tag}")
            
            # 构造要存的对象，追加写入
            log_entry = {"id": res['id'], "tag": tag}
            f_out.write(json.dumps(log_entry, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    # 执行验证
    validate_intents("D:/mcpIntentVerification/data/ASTRA/intent_results.jsonl", "D:/mcpIntentVerification/data/ASTRA/test.json",
                     "D:/mcpIntentVerification/data/ASTRA/verify_results.json")