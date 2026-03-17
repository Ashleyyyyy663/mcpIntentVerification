from datasets import load_dataset
'''
def verify_toucan_env():
    print("正在连接 Hugging Face 并尝试流式加载 Toucan-1.5M SFT 数据集...")
    
    try:
        # 使用 streaming=True 可以实现秒开，它只下载必要的数据块
        # data_dir="SFT" 指定只看 SFT 文件夹下的数据
        dataset = load_dataset(
            "Agent-Ark/Toucan-1.5M", 
            data_dir="SFT", 
            split="train", 
            streaming=True
        )

        print("✅ 环境连接成功！正在读取前 3 条数据内容：\n" + "="*50)

        # 遍历前 3 条数据
        for i, example in enumerate(dataset.take(3)):
            print(f"--- 数据样本 {i+1} ---")
            print(f"UUID: {example.get('uuid')}")
            # 打印 tools 的前 100 个字符，防止太长刷屏
            print(f"工具定义预览: {str(example.get('tools'))}...")
            # 打印对话轮数
            messages = example.get('messages', [])
            print(f"对话轮数: {len(messages)}")
            print("-" * 30)

        print("="*50)
        print("🎉 验证完成！你的环境可以正常解析 Toucan 数据。")

    except Exception as e:
        print("\n❌ 验证失败，可能的原因：")
        print(f"1. 网络问题：请检查是否需要开启代理访问 Hugging Face。")
        print(f"2. 依赖缺失：请确保已运行 pip install datasets pandas pyarrow")
        print(f"\n错误详情: {e}")

if __name__ == "__main__":
    verify_toucan_env()
    '''