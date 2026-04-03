import json

def compute_metrics(tp, fp, fn):
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return precision, recall, f1

def evaluate_performance(gt_file, pred_file, save_path):
    # 1. 加载 Ground Truth (test_extract.json)
    with open(gt_file, 'r', encoding='utf-8') as f:
        gt_data = json.load(f)
        # 将其转为字典以便通过 ID 快速查找，确保 ID 匹配
        # 如果 test_extract.json 没有 ID，这里需要根据索引对应
        gt_dict = {item.get('id', i): str(item['match_tag']).lower() 
        for i, item in enumerate(gt_data)}

    # 2. 加载预测结果 (varify_results.jsonl)
    preds = {}
    with open(pred_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                # 统一转为小写字符串对比
                preds[item['id']] = str(item['server_pred_tag']).lower()

    # 接上面的步骤 2
    final_output = []
    for idx, gt_tag in gt_dict.items():
       final_output.append({
            "id": idx+1,#从1开始而不是零
            "server_pred_tag": preds.get(idx+1),
            "match_tag": gt_tag
        })
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(final_output, f, indent=4, ensure_ascii=False)

    # 3. 计算混淆矩阵数据
    labels = ["correct", "wrong", "null"]
    metrics = {label: {"tp": 0, "fp": 0, "fn": 0} for label in labels}
    correct_total = 0
    total = 0

    # 4. 增加MCPserver和tool的正确率评估
    # MCP评估
    mcp_tp = mcp_fp = mcp_fn = 0

    # Tool评估
    tool_tp = tool_fp = tool_fn = 0

    for idx, gt_tag in gt_dict.items(): 
        #print(idx) 
        # #print(gt_tag) 
        pred_tag = preds.get(idx) 
        if pred_tag is None: 
            continue 
        total += 1 
        if gt_tag == pred_tag: 
            correct_total += 1 
            metrics[gt_tag]["tp"] += 1 
        else: 
            metrics[gt_tag]["fn"] += 1 # 本该是这个标签但没预测对 
        if pred_tag in metrics: 
            metrics[pred_tag]["fp"] += 1 # 不该是这个标签但预测成了它

        # --- MCP评估 ---
        gt_mcp = 1 if gt_tag in ["correct", "wrong"] else 0
        pred_mcp = 1 if pred_tag in ["correct", "wrong"] else 0

        if gt_mcp == 1 and pred_mcp == 1:
            mcp_tp += 1
        elif gt_mcp == 0 and pred_mcp == 1:
            mcp_fp += 1
        elif gt_mcp == 1 and pred_mcp == 0:
            mcp_fn += 1

        # --- Tool评估（只在server正确时）---
        if gt_mcp == 1:
            gt_tool = 1 if gt_tag == "correct" else 0
            pred_tool = 1 if pred_tag == "correct" else 0

            if gt_tool == 1 and pred_tool == 1:
                tool_tp += 1
            elif gt_tool == 0 and pred_tool == 1:
                tool_fp += 1
            elif gt_tool == 1 and pred_tool == 0:
                tool_fn += 1
    
    
    # 4. 输出结果
    print("\n" + "="*40)
    print("MCP Server Evaluation")
    p, r, f1 = compute_metrics(mcp_tp, mcp_fp, mcp_fn)
    print(f"Precision: {p:.2%}, Recall: {r:.2%}, F1: {f1:.2%}")

    print("\nTool Evaluation (only when MCP correct)")
    p, r, f1 = compute_metrics(tool_tp, tool_fp, tool_fn)
    print(f"Precision: {p:.2%}, Recall: {r:.2%}, F1: {f1:.2%}")
    print("="*40)

    print(f"{'='*40}")
    print(f"总体准确率 (Overall Accuracy): {correct_total/total:.2%}" if total > 0 else "无匹配数据")
    print(f"{'='*40}")
    print(f"{'Label':<10} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10}")
    print("-" * 50)

    for label in labels:
        tp = metrics[label]["tp"]
        fp = metrics[label]["fp"]
        fn = metrics[label]["fn"]

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        print(f"{label:<10} | {precision:<10.2%} | {recall:<10.2%} | {f1:<10.2%}")
    print(f"{'='*40}")

# 执行评估
# 请确保你的 test_extract.json 包含 id 字段，否则代码需微调
evaluate_performance('D:/mcpIntentVerification/data/ASTRA/processed/test_extract.json', 
                     'D:/mcpIntentVerification/data/ASTRA/processed/verify_results_3.jsonl',
                     'D:/mcpIntentVerification/data/ASTRA/processed/compare_results.jsonl')