import json
from intentAgent import LocalIntentAgent
from authServer import AuthorizationServer

class MockMCPServer:
    def __init__(self, auth_server):
        self.auth_server = auth_server

    def handle_call(self, token, tool_name, tool_params):
        # 对应流程图步骤 (3) & (4): Verification & Allow/Deny
        is_allowed, message = self.auth_server.validate_token(
            token, tool_name, tool_params.get("query", "")
        )
        return {"status": "Allow" if is_allowed else "Deny", "detail": message}

def run_experiment():
    agent = LocalIntentAgent()
    auth_service = AuthorizationServer()
    mcp_mock = MockMCPServer(auth_service)

    # 计数器初始化
    stats = {
        "total": 0,
        "extraction_pass": 0,
        "auth_allow": 0,
        "fail_no_intent": 0
    }

    with open("data/processed/hwu_test.json", "r") as f:
        test_cases = json.load(f)

    print(f"{'ID':<15} | {'Extraction':<12} | {'Auth Status':<10} | {'Detail'}")
    print("-" * 85)

    for case in test_cases:
        stats["total"] += 1
        
        # Step (1): Intent Extraction
        extracted = agent.extract(case["text"])
        
        # 对比数据集标签
        extraction_correct = (extracted["intent_action"] == case["semantic"]["action"])
        if extraction_correct:
            stats["extraction_pass"] += 1
        
        status_tag = "PASS" if extraction_correct else "FAIL"

        # Step (2): Issue Token
        token = auth_service.issue_token(extracted)
        
        if not token:
            stats["fail_no_intent"] += 1
            print(f"{case['id']:<15} | {status_tag:<12} | Deny       | No intent detected")
            continue

        # Step (3) & (4): Verification
        sim_request = {
            "tool": case["semantic"]["action"],
            "params": {"query": case["semantic"]["resource"]}
        }

        response = mcp_mock.handle_call(
            token, 
            sim_request["tool"], 
            sim_request["params"]
        )

        if response["status"] == "Allow":
            stats["auth_allow"] += 1

        print(f"{case['id']:<15} | {status_tag:<12} | {response['status']:<10} | {response['detail']}")

    # --- 最终统计输出 ---
    print("-" * 85)
    print(f"Experimental Results Summary:")
    print(f"Total Test Cases: {stats['total']}")
    
    # 意图提取准确率 (NLP 性能)
    extract_rate = (stats['extraction_pass'] / stats['total']) * 100
    print(f"Intent Extraction Success Rate: {extract_rate:.2f}% ({stats['extraction_pass']}/{stats['total']})")
    
    # 授权成功率 (系统可用性)
    auth_rate = (stats['auth_allow'] / stats['total']) * 100
    print(f"Overall Authorization Success Rate: {auth_rate:.2f}% ({stats['auth_allow']}/{stats['total']})")
    
    print(f"Failed due to 'No Intent Detected': {stats['fail_no_intent']}")

if __name__ == "__main__":
    run_experiment()