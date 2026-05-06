from typing import Dict

class DataItem:
    def __init__(self):
        # intent_is_multi_turn 和 scene 字段仅TOUCAN有
        self.uid = None
        self.input_question = None
        self.intent_action = None
        self.intent_resource = None
        self.intent_parameter = None
        self.intent_is_multi_turn = None
        self.scene = None
        self.history = None
        self.pred_mcp = []  # 修改为数组格式
        self.pred_tool = []  # 修改为数组格式
        self.gt = None

class BaseDataset:
    def __init__(self):
        self.type = ""
        self.dir = ""
        self.mcp_keywords = None
        self.tool_description = None
        
        # for
        self.data_items = []

    def get_item(self, idx: int):
        return {}
    
    
    