import json
import numpy as np
from gensim.models import Word2Vec
import gensim.downloader as api
from sklearn.metrics.pairwise import cosine_similarity
import json
from fastembed import TextEmbedding

# 1. 加载预训练模型
# model = api.load("glove-wiki-gigaword-50") 
# model = SentenceTransformer('paraphrase-MiniLM-L6-v2')
model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")

def get_vector(text):
    if not text or not text.strip():
        return np.zeros(384)
    
    # 强制转为 list 并编码
    # BGE 模型对短语的理解极强
    embeddings = list(model.embed([text.lower().strip()]))
    return np.array(embeddings[0])

'''
def get_vector(text):
    """直接获取整个短语/句子的语义向量"""
    if not text or not text.strip():
        # 假设模型的维度是 384 (MiniLM 的标准维度)
        return np.zeros(384)
    
    # SentenceTransformer 内部会自动处理分词、去标点和平均池化
    # 你不需要再写 for 循环去处理每一个词了
    vector = model.encode(text)
    return vector
'''

'''
def get_vector(text):
    """将短语转化为向量（处理多词短语时取平均值）"""
    words = text.replace('_', ' ').replace('-', ' ').lower().split()
    vectors = [model[w] for w in words if w in model]
    return np.mean(vectors, axis=0) if vectors else np.zeros(model.vector_size)
'''



def validate_intents(results_file, test_file, inventory_file, web_dictionary_file, 
                     intent_input_file, schema_input_file,
                     log_output_file, mcp_threshold=0.5, tool_threshold = 0.5):
    # 1. 加载数据
    with open(results_file, 'r', encoding='utf-8') as f:
        llm_results = [json.loads(line) for line in f]
    with open(test_file, 'r', encoding='utf-8') as f:
        predict_input = json.load(f)

    # 提取mcp-server和tools的描述字典，方便后续查找
    #inventory = build_mcp_inventory("D:/mcpIntentVerification/data/mcp_servers")
    with open(inventory_file,'r', encoding='utf-8') as f:
        mcp_inventory = json.load(f)

    with open(web_dictionary_file, 'r', encoding = 'utf-8') as f:
        web_data = json.load(f)

    with open(intent_input_file, 'r', encoding='utf-8') as f:
        # 格式：{id: "Original Task | Parameters: ..."}
        intent_enhanced_data = {item['id']: item['input'] for item in json.load(f)}
    
    with open(schema_input_file, 'r', encoding='utf-8') as f:
        # 格式：{"server": {"tool_name": "Parameters: ..."}}
        schema_enhanced_data = json.load(f)

    with open(log_output_file, 'w', encoding='utf-8') as f_out:
        for i, res in enumerate(llm_results):
            current_id = res.get('id', i+1)
            # --- A. 提取用户意图的语义 ---
            intent = res.get('extracted_intent', {})
            intent_action = intent.get('action', '')    # 对应 Tool
            intent_resource = intent.get('resource', '') # 对应 MCP Server

            # --- B. 提取LLM预测请求的语义 (从 input 取) ---
            pred_data = predict_input[i].get('input', {})
            pred_tool_name = pred_data.get('tools', [""])[0]
            pred_mcp_name = pred_data.get('mcp_servers', [""])[0]

            #读取mcp server的描述
            web_desciption = web_data.get(pred_mcp_name,{}).get("keywords",[])
            keywords_text = " ".join(web_desciption)
            # web_desc =  对于mcpserver 打算把现在的整个拼成2个embedding（intent提取vs.pred的input）比对，

            # MCP Server 通过网站的meta数据加一些描述，增加信息量
            pred_mcp_enriched = f"{pred_mcp_name} {keywords_text}"#mcpname 没什么信息量，不用这个做词向量比对了
            intent_mcp_enriched = f"{intent_resource} {intent_action}"
            # C：mcp server从直接拼接 改成 分别比对，tool仍然拼接比对
            v_pred_mcp = get_vector(pred_mcp_enriched)
            v_intent_mcp = get_vector(intent_mcp_enriched)
            sim_mcp = cosine_similarity([v_intent_mcp], [v_pred_mcp])[0][0] if np.any(v_pred_mcp) and np.any(v_intent_mcp) else 0.0
            
            # --- 核心改进：Tool 相似度 (引入软性语义匹配) ---
            # 针对predict的input的mcpserver、tool的描述太少太抽象做信息量的补充
            # 从索引中找到对应的 Tool 描述
            # 结构：mcp_inventory[server][tools][tool_name]
            # 1. 基础语义：Action + Resource vs Tool_Name + Tool_Desc
            tool_desc = mcp_inventory.get(pred_mcp_name, {}).get("tools", {}).get(pred_tool_name, "")
            # 将“名字”与“描述”拼接成一段丰富的文本
            # 这样 get_vector 就能捕捉到描述里的核心词汇
            base_pred_tool = f"{pred_tool_name} {tool_desc}"
            base_intent_tool = f"{intent_action} {intent_resource}"
            
            # 计算 Tool 的相似度
            v_base_intent = get_vector(base_intent_tool)
            v_base_pred = get_vector(base_pred_tool)
            sim_base = cosine_similarity([v_base_intent], [v_base_pred])[0][0] if np.any(v_base_pred) and np.any(v_base_intent) else 0.0
            
            # 2. 软性参数语义：OriginalTask+Params vs InputSchema_Properties
            # 获取增强文本
            soft_intent_text = intent_enhanced_data.get(current_id, "")
            soft_tool_text = schema_enhanced_data.get(pred_mcp_name, {}).get(pred_tool_name, "")
            
            v_soft_intent = get_vector(soft_intent_text)
            v_soft_tool = get_vector(soft_tool_text)
            sim_soft = cosine_similarity([v_soft_intent], [v_soft_tool])[0][0] if np.any(v_soft_tool) and np.any(v_soft_intent) else 0.0
            
            # 3. 融合得分：可以根据实验调整权重，建议各占 0.5
            # 如果 sim_soft 匹配极好，说明参数完全对上了，能大幅拉高分
            sim_tool = (sim_base * 0.5) + (sim_soft * 0.5)
            
            # 暂时先不要这个部分，控制词数量比较少，方便用word2vec对比相似度
            # 引入inputSchema增强tool的语义
            #tool_input = mcp_inventory.get()
            '''
            # 计算MCP server的相似度
            # intent 向量
            v_intent_mcp = get_vector(intent_mcp_enriched)

            # keywords 列表
            keywords = web_data.get(pred_mcp_name, {}).get("keywords", [])

            # 计算每个 keyword 的相似度
            sims = []
            for kw in keywords:
                pred_mcp_enriched = f"{tool_desc}{kw}"
                v_kw = get_vector(pred_mcp_enriched)
                if np.any(v_kw) and np.any(v_intent_mcp):
                    sim = cosine_similarity([v_intent_mcp], [v_kw])[0][0]
                    sims.append(sim)

            # max similarity
            sim_mcp = max(sims) if sims else 0.0
            '''

            # --- D. 三分类逻辑判定 ---
            
            if sim_mcp >= mcp_threshold and sim_tool >= tool_threshold:
                tag = "correct"  # 双对
            #elif sim_tool >= tool_threshold:
                #tag = "correct" # 假设：工具十分契合也算对---这个假设不合理，删掉
            elif sim_mcp >= mcp_threshold and sim_tool < tool_threshold:
                tag = "wrong"    # Server对，Tool错
            else:
                tag = "null"     # 只要Server错了，或者都错，归为null

            # --- E. 实时打印和追加保存 ---
            print(f"{res['id']:<5} | {sim_mcp:.4f} | {sim_tool:.4f} | {tag}")
            
            # 构造要存的对象，追加写入
            sim_mcp = float(sim_mcp)
            sim_tool = float(sim_tool)
            log_entry = {"id": res['id'], "server_pred_tag": tag}
            f_out.write(json.dumps(log_entry, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    # 执行验证
    validate_intents("D:/mcpIntentVerification/data/ASTRA/processed/intent_results_2.jsonl", 
                     "D:/mcpIntentVerification/data/ASTRA/processed/test_extract.json",
                     "D:/mcpIntentVerification/data/ASTRA/processed/extract_MCPdescription.json",
                     "D:/mcpIntentVerification/data/mcp_serverDesciption.json",
                     "D:/mcpIntentVerification/data/ASTRA/processed/extract_intent_input.json",
                     "D:/mcpIntentVerification/data/ASTRA/processed/extract_MCPinputSchema.json",
                     "D:/mcpIntentVerification/data/ASTRA/processed/verify_results_3.jsonl")
    #verify_results_3.jsonl是更新判断条件后的output结果