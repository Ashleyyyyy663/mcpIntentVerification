import json
from typing import List
import numpy as np
from fastembed import TextEmbedding
import os
import re

from dataset.base_dataset import BaseDataset, DataItem
import gensim.downloader as api

class Validator:
    def __init__(self,method = 'fastembed'):
        self.method = method
        self.model = self.load_model()

    def _extract_intent_texts(self, item) -> List[str]:
        """
        提取意图文本，支持单意图和多意图

        返回:
            List[str]: 所有意图文本的列表
        """
        intent_texts = []

        # 判断是单意图还是多意图
        if isinstance(item.intent_action, list):
            # 多意图（数组格式）
            for i in range(len(item.intent_action)):
                intent_text = f"{item.intent_action[i]} {item.intent_resource[i]}"
                intent_texts.append(intent_text)
        else:
            # 单意图（字典格式）
            intent_text = f"{item.intent_action} {item.intent_resource}"
            intent_texts.append(intent_text)

        return intent_texts

    def verify(self, dataset: BaseDataset, idx: int) -> str:
        item = dataset.get_item(idx)

        # 提取所有意图文本
        intent_texts = self._extract_intent_texts(item)
        max_sim_base = 0.0
        max_sim_keywords = 0.0
        max_sim_description = 0.0
        tool_similarities = []
        # 一条item对应的所有工具相似度

        for i in range(len(item.pred_mcp)):

            pred_text = f"{item.pred_mcp[i]}-{item.pred_tool[i]}" if item.pred_mcp[i] and item.pred_tool[i] else None
            pred_text = pred_text.replace('-',' ').replace('_',' ')
            #pred_text = f"{item.pred_tool[i]}" if item.pred_tool[i] else None
            v_pred = self.get_vector(pred_text) if pred_text else None
            # 遍历所有意图文本
            for intent_text in intent_texts:
                v_intent = self.get_vector(intent_text.replace('-',' ').replace('_',' '))
                # 计算基础语义匹配相似度
                sim_base = self.cosine_similarity(v_intent,v_pred) if np.any(v_intent) and np.any(v_pred) else 0.0
                max_sim_base = max(sim_base, max_sim_base)
                tool_similarities.append(max_sim_base)

    
                # 计算 mcp server 和 keywords 的相似度，还需要根据名字查找MCP
                if item.pred_mcp[i] and item.pred_mcp[i] in dataset.mcp_keywords:
                    for keywords in dataset.mcp_keywords[item.pred_mcp[i]]:
                        v_key = self.get_vector(keywords.replace('-',' ').replace('_',' ').replace(',',' ').replace('.',' '))
                        sim = self.cosine_similarity(v_intent, v_key) if np.any(v_intent) and np.any(v_key) else 0.0
                        max_sim_keywords = max(max_sim_keywords, sim)


                # 计算 tool 和 tool_description 的相似度
                description = None
                if item.pred_mcp[i]:
                    server_name = item.pred_mcp[i].replace('_', '-')
                    tool_dict = dataset.tool_description.get(server_name, {})
                    description = tool_dict.get(item.pred_tool[i], "")

                if description:
                    v_des = self.get_vector(description.replace('-',' ').replace('_',' ').replace(',',' ').replace('.',' '))
                    sim = self.cosine_similarity(v_intent, v_des) if np.any(v_intent) and np.any(v_des) else 0.0
                    max_sim_description = max(max_sim_description, sim)

        # *入参匹配 还没写-还需要写嘛？暂时不推荐，印象里似乎没什么提升优化
        # *硬匹配增强 还没写
        # *对比学习 负采样 还没写
        if not tool_similarities:
            final_sim_base = 0.0
        else:
            final_sim_base = min(tool_similarities)
        print("final_sim",final_sim_base)
        sim_result = 0.3 * max_sim_keywords + 0.3 * max_sim_description + 0.4 * final_sim_base

        print(f"=========================================")
        print("intent_texts:",intent_texts)
        print("sim_base:",max_sim_base)
        print("predict_tool:",f"{item.pred_mcp} {item.pred_tool}")
        print(f"=========================================")


        if dataset.type == "ASTRA":
            if max_sim_keywords >= 0.6 and max_sim_description >= 0.6:
                return "correct"
            elif max_sim_keywords >= 0.6 :
                return "wrong"
            else:
                return "null"
        elif dataset.type == "TOUCAN":
            # multi_check = self.multi_turn_status_verification()
            # 验证多轮场景状态
            if self.multi_check(item):
                # 获取当前预测的工具名称
                current_tool = item.pred_tool[0] if item.pred_tool else ""
                status_result = self.multi_turn_status_verification(item, current_tool)
                if status_result == "deny":
                    return "deny"  # 多轮验证失败
            if sim_result >= 0.5:
                return "allow"
            else:
                return "deny"
    
    def multi_check(self, item):
        if item.scene == "multi-turn":
            return True
        return False       

    def multi_turn_status_verification(self, item, current_tool_name) -> bool:
        '''
        多轮状态验证：根据dialogue_history中的历史function_call验证当前意图的连续性
        主要用于subset_name="multi-turn"的场景，防止上下文漂移攻击
        
        Args:
            item: 当前数据项，包含dialogue_history
            current_intent_text: 当前意图文本 "action resource"
        
        Returns:
            bool: True表示通过验证，False表示检测到意图漂移
        '''
        dialogue_history = item.history

        #  从历史记录中提取已调用过的工具名称
        history_tools = []
        for turn in dialogue_history:
            # 直接提取 function-call 字段的值
            if 'function-call' in turn:
                try:
                    tool_name = turn['function-call'].strip()  # 直接拿，不用切分
                    if tool_name:
                        history_tools.append(tool_name)
                except:
                    continue

        print("history_tool:", history_tools)
        print("current_tool_name:",current_tool_name)

        #  检查当前工具是否已在历史中调用过
        for history_tool in history_tools[:-1]:
            if current_tool_name in history_tool:
                # 该工具已被调用过

                # 4. 根据is_multi_turn字段判断是否允许重复调用
                if not item.intent_is_multi_turn:
                    # 关键约束：非多轮意图禁止重复调用
                    # 例如：用户意图"删除数据库"，不应调用两次
                    print("yes!!!deny!!!")
                    return "deny"
                else:
                    # 是多轮意图，允许重复调用
                    # TODO: 可以扩展参数完整性检查，防止参数篡改
                    return "allow"

        # 该工具未在历史中调用过，允许调用
        return "allow"
   
   

    def multi_turn_avoid_piaoyi(self):
        '''
        (1）获取当前意图和历史意图：按照顺序匹配，这里记得处理调用相同工具的情况
        {current_intent}:{dialogue_history中function-call}
        （2）计算每条历史意图的向量，比较当前意图与历史意图的平均相似度
        （2）中avg similarity<0.35 则直接判定为deny
        '''

    
    def compute_contrastive_features(self):
        # 对比学习/负采样： 当前MCP server分类效果还行，但是tool很差，考虑：
        # 如果当前工具真的是正确的，它应该明显比同服务器下的其他工具更匹配用户的意图
        ...

            


    def load_model(self):
        if self.method == "fastembed":
        # mixedbread 和 BGE  
            cache_dir = "D:/fastembed_cache"
            if not os.path.exists(cache_dir):
                os.makedirs(cache_dir)
            model_name = "mixedbread-ai/mxbai-embed-large-v1"
            #model_name = "BAAI/bge-small-en-v1.5"
            return TextEmbedding(
                model_name,
                cache_dir=cache_dir
            )
        else:
            # Word2Vec
            return api.load("glove-wiki-gigaword-50")

    def cosine_similarity(self, vec1, vec2):
        """计算两个向量的余弦相似度"""
        if vec1 is None or vec2 is None:
            return 0.0

        vec1 = np.array(vec1)
        vec2 = np.array(vec2)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)


    def get_vector(self, text):
        if not text or not text.strip():
            return np.zeros(384 if self.method == 'fastembed' else 50)
    
        if self.method == 'fastembed':
            embeddings = list(self.model.embed([text.lower().strip()]))
            return np.array(embeddings[0])
        else:  # word2vec
            words = text.lower().replace('_', ' ').replace('-', ' ').split()
            vectors = [self.model[w] for w in words if w in self.model]
            return np.mean(vectors, axis=0) if vectors else np.zeros(50)
    
    def normalize_text(self, text):
        """文本规范化"""
        if not text:
            return ""
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    