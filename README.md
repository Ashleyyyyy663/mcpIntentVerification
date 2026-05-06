### MCP Server Intent Extractor and Verification ###

install the python environment

`conda env create -f environment.yml`

install spacy model

`python -m spacy download en_core_web_sm`

### 实验进度

已整理的最终版代码：数据加载在 dataset/中，用verification.py验证，用evaluate.py做结果评估，入口函数在main.py

使用的TOUCAN数据集：https://huggingface.co/datasets/Agent-Ark/Toucan-1.5M
存放路径 data/toucan/Qwen3


下面是没有整理的版本，写论文时可以忽略：
目前做了两个实验，由于运行脚本比较分散，且有很多处理分析脚本，为了便于查找与阅读，写下两个实验的脚本运行顺序：

（1） 基于 ASTRA 数据集的模型可用性实验：

A. 跑通流程，建立我们的模型，获得在 ASTRA 上的结果
intentAgent.py(提取意图) --> authServer_enhanced.py(验证意图，给出预测请求为 correct/wrong/null 的结果) --> results_evaluation.py(结果分析输出，比对预测结果与gt结果，计算precision、recall、acc 等指标)

B. 和传统MCP授权验证做对比，得到scope-based + JSON 校验的实验结果，将结果与我们的模型在A中获得的结果对比，证明相比传统模型有提升
scope_baseline.py(scope-based方法推断用户角色、检查该角色是否有权访问该服务器与工具) 中调用 json_schema_validator.py(可选，对于input参数进行格式验证)
cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --output ../results/scope_baseline_results.json

（2） 基于 TOUCAN 真实数据集增强的攻击场景测试实验：

extract_toucan_50.py(提取50条TOUCAN数据，并获取增强内容) --> extract_current_intent.py(从用户自然语言 quesition 中获取结构化意图，填充进对应字段) --> authServer_risk_test.py(根据约束字段与相似度匹配意图，验证调用是否该被 allow/deny)

