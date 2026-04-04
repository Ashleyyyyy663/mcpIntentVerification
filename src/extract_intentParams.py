import json


def format_parameters(params):
    """
    把 parameters dict 转成可读字符串
    """
    if not params:
        return ""

    parts = []
    for k, v in params.items():
        # list → 用逗号拼接
        if isinstance(v, list):
            v_str = ", ".join(map(str, v))
        else:
            v_str = str(v)

        parts.append(f"{k}={v_str}")

    return "; ".join(parts)


def build_intent_input(jsonl_path, output_path):
    results = []

    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            data = json.loads(line)

            original_task = data.get("original_task", "")
            params = data.get("extracted_intent", {}).get("parameters", {})

            param_str = format_parameters(params)

            # ✅ 拼接（核心）
            combined_text = original_task
            if param_str:
                combined_text += " | Parameters: " + param_str

            results.append({
                "id": data.get("id"),
                "input": combined_text
            })

    # 写入 JSON
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"✅ Done! Saved to {output_path}")
    print(f"📊 共处理样本数: {len(results)}")


if __name__ == "__main__":
    input_jsonl = "D:/mcpIntentVerification/data/ASTRA/processed/intent_results_2.jsonl"
    output_json = "D:/mcpIntentVerification/data/ASTRA/processed/extract_intent_input.json"

    build_intent_input(input_jsonl, output_json)