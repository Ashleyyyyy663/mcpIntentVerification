import json
import random

def extract_balanced_json(input_file, output_file, samples_per_class=60, seed=42):
    """
    从输入文件中随机抽取平衡数据集，每个类别抽取指定数量样本

    Args:
        input_file: 输入JSON文件路径
        output_file: 输出JSON文件路径
        samples_per_class: 每个类别需要抽取的样本数量，默认60
        seed: 随机种子，确保实验可重复，默认42
    """
    # 设置随机种子，确保实验可重复
    random.seed(seed)
    print(f"使用随机种子: {seed}")
    # 1. 读取原始数据
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 2. 按 match_tag 分类
    # 注意：如果你的 json 里 match_tag 是字符串 "null"，代码已做兼容
    groups = {
        "correct": [],
        "wrong": [],
        "null": []
    }

    for item in data:
        tag = str(item.get("match_tag", "null")).lower()
        if tag in groups:
            groups[tag].append(item)

    # 3. 统计各类别数量
    print("数据类别统计:")
    for tag, items in groups.items():
        print(f"  {tag}: {len(items)} 条")

    # 4. 设置每个类别的目标数量
    target_counts = {
        "correct": samples_per_class,
        "wrong": samples_per_class,
        "null": samples_per_class
    }

    extracted_data = []

    # 5. 随机抽取
    for tag, count in target_counts.items():
        if len(groups[tag]) < count:
            print(f"警告: {tag} 类别样本不足 (现有 {len(groups[tag])}，需要 {count})")
            # 如果样本不足，则取该类别的最大值
            extracted_data.extend(groups[tag])
            print(f"  已抽取全部 {len(groups[tag])} 条")
        else:
            extracted_data.extend(random.sample(groups[tag], count))
            print(f"  已随机抽取 {count} 条")

    # 6. 随机打乱最终结果的顺序
    random.shuffle(extracted_data)

    # 7. 保存为新的 JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(extracted_data, f, indent=2, ensure_ascii=False)

    print(f"\n成功！已将 {len(extracted_data)} 条数据保存至 {output_file}")
    print(f"类别分布: correct={sum(1 for item in extracted_data if str(item.get('match_tag', 'null')).lower() == 'correct')}, "
          f"wrong={sum(1 for item in extracted_data if str(item.get('match_tag', 'null')).lower() == 'wrong')}, "
          f"null={sum(1 for item in extracted_data if str(item.get('match_tag', 'null')).lower() == 'null')}")

# 执行转换 - 从原始数据集抽取每个类别60条，共180条
if __name__ == "__main__":
    # 设置随机种子为42，确保每次运行结果相同
    extract_balanced_json(
        input_file='D:/mcpIntentVerification/data/ASTRA/test.json',
        output_file='D:/mcpIntentVerification/data/ASTRA/processed/test_extract_180.json',
        samples_per_class=60,
        seed=42
    )