# Scope-based Authorization Baseline 使用文档

# 运行的命令行：

cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --schema ../data/ASTRA/processed/extract_MCPinputSchema_converted.json --output ../results/scope_baseline_results.json

## 前言
这个目录包含了传统的基于Scope的授权方法（baseline），以及JSON Schema验证器的实现，用于与我们的意图验证模型进行对比实验。

## 文件结构

### 核心文件
- `src/scope_baseline.py`: 增强的Scope-based授权器
  - 支持ASTRA数据格式
  - 集成JSON Schema校验
  - 输出三分类结果（correct/wrong/null）
  - 兼容authServer_enhanced接口

- `src/json_schema_validator.py`: JSON Schema参数验证器
  - 验证MCP服务器定义的参数格式
  - 支持类型、范围、枚举、正则表达式等约束
  - 可独立使用或集成到其他模块

- `src/test_scope_baseline.py`: 快速测试脚本
  - 单次授权测试
  - ASTRA格式数据处理测试

## 快速开始

### 安装依赖
```bash
# 确保json_schema_validator.py在Python路径中
cd src
```

### 1. 单次授权测试
```bash
cd src
python scope_baseline.py single --server github-official --tool create_pull_request
```

### 2. ASTRA格式数据批量验证

**重要更新**：从test_file直接读取预测结果，不需要单独的predictions文件

#### 模式1：纯Scope-based（仅权限检查）

```powershell
cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --output ../results/scope_baseline_results.json
```

**说明**：只检查用户角色是否有权限访问该工具和服务器，这是传统的baseline方法

#### 模式2：Scope+JSON（权限+参数校验）

```powershell
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --schema ../data/ASTRA/processed/extract_MCPinputSchema.json --output ../results/scope_baseline_with_schema.json
```

**说明**：在权限检查基础上，增加JSON Schema参数格式验证，更接近生产环境的严格授权

#### 两种模式的区别

| 特性 | 模式1（纯Scope） | 模式2（Scope+JSON） |
|------|-----------------|-------------------|
| **验证内容** | 仅检查权限 | 权限 + 参数格式 |
| **安全性** | 基础 | 更高 |
| **误拒率** | 较低 | 可能更高 |
| **适用场景** | 快速baseline | 生产级严格授权 |
| **运行速度** | 快 | 稍慢 |

#### 工作原理

- `--test-file` 指向包含 `input` 和 `groundtruth` 的ASTRA格式文件
- `input.tools` 和 `input.mcp_servers` 作为预测的工具和服务器
- `groundtruth` 仅用于后续对比评估，不参与授权决策（保证baseline独立性）
- `--schema` 是可选参数，提供后启用JSON参数验证，不提供则跳过验证

### 3. 快速测试
```bash
cd src
python test_scope_baseline.py --test single
python test_scope_baseline.py --test astra
```

## 运行 Scope-based Baseline

### PowerShell单行命令

```powershell
cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --output ../results/scope_baseline_results.json
```

**效果**: 
- 生成 `../results/scope_baseline_results.json`，包含所有样本的授权决策
- 控制台输出统计信息：MCP Server评估、Tool评估、详细分类报告、聚合指标
- 自动生成 `../results/scope_baseline_results_stats.json`，包含详细统计

**可选参数**: 
- 添加 `--schema ../data/ASTRA/processed/extract_MCPinputSchema.json` 启用JSON参数验证
- 添加 `--web-dict ../data/mcp_serverDesciption.json` 加载扩展描述

### 批量测试ASTRA数据集（完整示例）

以下是完整的工作流程，从运行测试到查看结果：

#### 步骤1：运行Scope-based测试

```powershell
cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --output ../results/scope_baseline_results.json
```

#### 预期输出示例

运行后控制台会显示类似以下内容：

```
✅ 第 1 条: correct | Tag: null
✅ 第 2 条: wrong | Tag: wrong
✅ 第 3 条: correct | Tag: correct
... [省略中间输出] ...
✅ 第 179 条: correct | Tag: correct
✅ 第 180 条: null | Tag: null

完成！共处理 180 条数据，结果保存至: ../results/scope_baseline_results.json

======================================================================
                            统计分析报告
======================================================================

📊 MCP Server 评估（正确/错误 vs 无法确定）
======================================================================
精确率: 0.8230 (82.30%)
召回率: 0.7890 (78.90%)
F1分数: 0.8060

🛠️  Tool 评估（仅在MCP Server正确时）
======================================================================
精确率: 0.9120 (91.20%)
召回率: 0.8750 (87.50%)
F1分数: 0.8930

🏆 总体性能
======================================================================
准确率: 0.7560 (75.60%)
样本总数: 180

📋 详细分类报告
======================================================================
类别       | Precision    | Recall       | F1-Score     | Support
correct    | 0.7890       | 0.8490       | 0.8180       | 60
wrong      | 0.7170       | 0.8440       | 0.7750       | 60
null       | 0.6460       | 0.8940       | 0.7500       | 60

📈 聚合指标
======================================================================
宏平均 (Macro):  P=0.717, R=0.862, F1=0.781
微平均 (Micro):  P=0.694, R=0.756, F1=0.724
加权平均 (Weighted): P=0.719, R=0.756, F1=0.730

📊 类别分布
correct   :   60 ( 33.3%)
wrong     :   60 ( 33.3%)
null      :   60 ( 33.3%)

======================================================================

✅ 详细统计已保存至: ../results/scope_baseline_results_stats.json
```

#### 步骤2：查看详细结果

测试完成后，会在 `../results/` 目录生成两个文件：

1. **scope_baseline_results.json** - 每条样本的详细决策
   ```bash
   cat ../results/scope_baseline_results.json | head -20
   ```

2. **scope_baseline_results_stats.json** - 详细统计指标
   ```bash
   # 使用python格式化显示
   cd ..
   python -c "import json; print(json.dumps(json.load(open('results/scope_baseline_results_stats.json')), indent=2))"
   ```

#### 步骤3：分析关键指标

重点关注以下指标：

1. **总体准确率**：反映整体的授权正确率
2. **MCP Server F1**：服务器选择能力
3. **Tool F1**：工具选择能力（更严格）
4. **各类别F1**：
   - `correct`类：正确授权的能力
   - `wrong`类：拒绝越权的能力
   - `null`类：识别边界情况的能力

### 常见结果解读

#### 情况1：所有样本都预测为null

```
⚠️  问题：所有180条样本都预测为null
```

**可能原因**：
1. 数据集标签分布：运行 `python debug_predictions.py` 检查match_tag分布
2. 权限配置太严格：检查scope_baseline_results.json中的scope_decision字段
3. Schema验证失败：如果使用--schema参数，检查参数格式

#### 情况2：准确率很低（<60%）

```
准确率: 0.4560 (45.60%)
```

**可能原因**：
1. 角色映射不匹配当前的测试数据
2. 数据集包含大量边界情况（null标签）
3. 需要使用更灵活的角色定义

#### 情况3：MCP Server F1高但Tool F1低

```
MCP F1: 0.9500 (95.00%)
Tool F1: 0.6500 (65.00%)
```

**说明**：
- Scope-based方法擅长识别正确的服务器
- 但在细粒度的工具选择上存在困难
- 这是预期内的，因为scope权限通常较粗粒度

### 输出结果

#### 1. scope_baseline_results.json

Scope-based授权的结果文件，包含每条样本的决策：

```json
[
  {
    "id": 1,
    "decision": "correct",
    "scope_decision": "allow",
    "schema_decision": "valid",
    "reason": "Scope authorized: 角色 'developer' 允许访问所有工具; Parameters valid: Schema validation not available",
    "role": "developer",
    "method": "scope-based",
    "match_tag": "correct",
    "predicted_tool": "create_pull_request",
    "predicted_server": "github-official",
    "groundtruth_tool": "create_pull_request"
  }
]
```

#### 2. scope_baseline_results_stats.json

运行结束后自动生成的详细统计报告：

```json
{
  "total_samples": 180,
  "overall_accuracy": 0.756,
  "mcp_evaluation": {
    "precision": 0.823,
    "recall": 0.789,
    "f1": 0.806
  },
  "tool_evaluation": {
    "precision": 0.912,
    "recall": 0.875,
    "f1": 0.893
  },
  "per_class_metrics": {
    "correct": {
      "tp": 45, "fp": 12, "fn": 8,
      "precision": 0.789, "recall": 0.849, "f1": 0.818
    },
    "wrong": {
      "tp": 38, "fp": 15, "fn": 7,
      "precision": 0.717, "recall": 0.844, "f1": 0.775
    },
    "null": {
      "tp": 42, "fp": 23, "fn": 5,
      "precision": 0.646, "recall": 0.894, "f1": 0.750
    }
  },
  "macro_average": { "precision": 0.717, "recall": 0.862, "f1": 0.781 },
  "micro_average": { "precision": 0.694, "recall": 0.756, "f1": 0.724 },
  "weighted_average": { "precision": 0.719, "recall": 0.756, "f1": 0.730 },
  "class_distribution": { "correct": 60, "wrong": 60, "null": 60 }
}
```

**新增指标说明：**

1. **MCP Server评估**：衡量能否正确识别MCP服务器
   - `precision`: 预测的correct+wrong中，真正是correct+wrong的比例
   - `recall`: 真实的correct+wrong中，被正确识别的比例
   - 反映Scope-based在服务器选择上的准确性

2. **Tool评估**（仅在MCP正确时）：衡量在服务器正确的前提下，工具选择的准确性
   - 只在MCP Server正确时评估Tool的correct vs wrong
   - 更严格地评估细粒度的工具选择能力

3. **聚合指标**：
   - **宏平均 (Macro)**：三类别的平均，不考虑样本数量差异
   - **微平均 (Micro)**：按总体TP/FP/FN计算，考虑样本不平衡
   - **加权平均 (Weighted)**：按样本数量加权，与整体准确率相关

4. **类别分布**：每个标签的样本数量，用于评估数据集平衡性


#### 2. 文本总结 (`comparison_summary.txt`)
易于阅读的总结报告：

```
======================================================
授权方法对比总结
======================================================

样本总数: 1000

【Intent-Based 方法】
  准确率:  0.8920 (89.20%)
  宏平均F1: 0.8750

【Scope-Based 方法】
  准确率:  0.7560 (75.60%)
  宏平均F1: 0.7340

【对比结果】
  准确率差异: +0.1360 (+13.60%)
  Intent优于Scope: 215 个样本
  Scope优于Intent: 45 个样本
```

### 预期结果解读

#### 场景 1: Intent-based 方法更优
```
✅ Intent-based方法准确率更高
   提升: +13.60% (0.1360)
✅ Intent-based在 21.5% 的样本上表现更优
   (215/1000 个样本)
```

**说明**: 你的意图验证方法显著优于传统的Scope-based方法

#### 场景 2: Scope-based 方法更优
```
⚠️  Scope-based方法准确率更高
   Intent需提升: +5.20%
⚠️  Scope-based在 15.2% 的样本上表现更优
   (152/1000 个样本)
```

**说明**: 需要分析和优化Intent-based方法在这些样本上的表现

#### 场景 3: 两种方法相当
```
• 两种方法准确率相当 (差异 < 1%)
```

**说明**: 两种方法的性能接近，可以进一步分析各自的优势场景

### 关键发现示例

对比评估会自动识别关键发现，例如：

```
💡 关键发现:
   ✅ Intent-based方法在识别正确调用方面表现更好
      （F1: 0.923 vs 0.812，提升 11.1%）
   ✅ 在越权访问（wrong标签）的识别上，Intent方法更精确
      （精确率: 0.854 vs 0.623）
   ⚠️  在边界情况（null标签）上，两种方法都有改进空间
      （召回率均 < 0.80）
```

## 与authServer_enhanced的集成

### 方法一：直接比较（推荐用于新实验）

```python
from src.scope_baseline import validate_astra_batch

# 在相同数据上运行baseline
validate_astra_batch(
    test_file_path="../data/ASTRA/processed/test_extract.json",
    predictions_file_path="../data/ASTRA/processed/intent_results_5.jsonl",
## JSON Schema验证器独立使用

### 基本用法

```python
from src.json_schema_validator import JSONSchemaValidator

# 初始化验证器
validator = JSONSchemaValidator(
    schema_file_path="../data/ASTRA/processed/extract_MCPinputSchema.json",
    web_dict_file_path="../data/mcp_serverDesciption.json"
)

# 验证参数
is_valid, message = validator.validate_tool_parameters(
    mcp_server="github-official",
    tool_name="create_pull_request",
    parameters={
        "title": "Test PR",
        "branch": "feature/test"
    }
)

print(f"Valid: {is_valid}, Message: {message}")
```

### 命令行用法

```bash
cd src
python json_schema_validator.py --schema ../data/ASTRA/processed/extract_MCPinputSchema.json --server github-official --tool create_pull_request --params '{"title": "Test", "branch": "main"}'
```

## 输出格式说明

### Scope Baseline输出（astra模式）

```json
[
  {
    "id": 1,
    "decision": "correct",
    "scope_decision": "allow",
    "schema_decision": "valid",
    "reason": "Scope: 角色 'developer' 允许访问所有工具; Schema: All parameters valid",
    "role": "developer",
    "method": "scope-based",
    "match_tag": "correct",
    "predicted_tool": "create_pull_request",
    "predicted_server": "github-official",
    "groundtruth_tool": "create_pull_request"
  }
]
```

### 字段说明

- `decision`: 最终决策（correct/wrong/null）
- `scope_decision`: Scope授权结果（allow/deny）
- `schema_decision`: Schema验证结果（valid/invalid/not_checked）
- `reason`: 详细原因说明
- `match_tag`: 当前任务的groundtruth标签

## 常见问题

### Q: 为什么需要JSON Schema验证？
A: Scope-based方法仅检查权限，不验证参数格式。添加JSON Schema可以识别明显的参数错误（如类型不匹配、缺少必填字段），提高安全性。

### Q: 如何选择baseline角色映射？
A: 当前使用基于服务器类型的启发式映射（如github-official → developer）。可以根据实际用户画像调整角色定义和映射关系。

### Q: 如何处理schema文件缺失？
A: 验证器会自动跳过验证（返回"valid"），不影响整体流程。建议逐步完善schema定义。

## 故障排查

### 问题 1: `ModuleNotFoundError: No module named 'src'`

**解决方案**: 确保在 `src` 目录下运行脚本
```bash
cd D:\mcpIntentVerification\src
python scope_baseline.py ...
```

### 问题 2: `FileNotFoundError`

**解决方案**: 检查文件路径是否正确
```powershell
# 使用绝对路径  
python scope_baseline.py --test-file "D:/mcpIntentVerification/data/ASTRA/processed/test_extract_180.json" --output "D:/mcpIntentVerification/results/scope_baseline_results.json"
```

### 问题 3: 运行后所有预测都是null

**可能原因 1**: Ground Truth标签分布
- 检查数据集的match_tag分布：`python debug_predictions.py`
- 如果大部分样本是null，说明数据集主要是边界情况

**可能原因 2**: Scope权限配置
- 检查角色映射是否太严格
- 查看生成的`scope_baseline_results.json`中的scope_decision字段

**可能原因 3**: Schema验证失败
- 如果使用了`--schema`参数，检查schema文件格式
- 尝试不使用schema参数运行，看是否正常

## 贡献指南

欢迎提交Issue和PR来改进baseline实现：

1. 完善角色权限映射
2. 添加更多schema验证规则
3. 优化性能
4. 增加测试覆盖率

## 版本历史

### v1.0 (2026-04-27)
- ✅ 初始版本发布
- ✅ Scope-based授权基线实现
- ✅ JSON Schema参数验证器
- ✅ 对比评估脚本
- ✅ 完整的文档和使用示例

## License

MIT
