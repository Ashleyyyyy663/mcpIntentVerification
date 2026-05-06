import json
import sys
import os
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# 添加项目根目录到Python路径，以便导入schema验证器
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from json_schema_validator import JSONSchemaValidator
except ImportError:
    JSONSchemaValidator = None

class ScopeBasedAuthorizer:
    """
    传统的基于Scope的授权方法基线
    模拟基于预定义角色和权限映射的访问控制

    增强版本：支持ASTRA数据格式，集成JSON Schema校验
    输出三分类：correct/wrong/null
    """

    def __init__(self, schema_file_path: Optional[str] = None, web_dict_file_path: Optional[str] = None):
        self.schema_validator = JSONSchemaValidator(schema_file_path, web_dict_file_path) if JSONSchemaValidator and schema_file_path else None

        # 定义角色及其权限映射
        self.role_scopes = {
            "developer": {
                "description": "开发人员角色",
                "allowed_servers": [
                    "github-official", "gitlab", "jira", "sonarqube",
                    "mongodb", "postgres", "redis", "jenkins",
                    "paper-search", "arxiv", "crossref", "iacr",
                    "semantic_scholar", "biorxiv", "medrxiv", "nasdaq-data-link"
                ],
                "allowed_tools": {
                    "github-official": ["*"],
                    "gitlab": ["*"],
                    "jira": ["*"],
                    "sonarqube": ["*"],
                    "mongodb": ["*"],
                    "postgres": ["*"],
                    "redis": ["*"],
                    "jenkins": ["*"],
                    "paper-search": ["*"],
                    "arxiv": ["*"],
                    "crossref": ["*"],
                    "iacr": ["*"],
                    "semantic_scholar": ["*"],
                    "biorxiv": ["*"],
                    "medrxiv": ["*"]
                }
            },
            "data_scientist": {
                "description": "数据科学家角色",
                "allowed_servers": [
                    "jupyter", "mlflow", "tensorflow-serving",
                    "mongodb", "postgres", "s3", "kafka",
                    "paper-search", "arxiv", "crossref", "semantic_scholar"
                ],
                "allowed_tools": {
                    "jupyter": ["*"],
                    "mlflow": ["*"],
                    "tensorflow-serving": ["*"],
                    "mongodb": ["read_*"],
                    "postgres": ["read_*"],
                    "s3": ["read_*"],
                    "kafka": ["consume"],
                    "paper-search": ["read_*"],
                    "arxiv": ["read_*"],
                    "crossref": ["read_*"],
                    "semantic_scholar": ["read_*"]
                }
            },
            "security_analyst": {
                "description": "安全分析师角色",
                "allowed_servers": [
                    "sonarqube", "owasp-zap", "nmap", "nessus",
                    "github-official", "gitlab"
                ],
                "allowed_tools": {
                    "sonarqube": ["*"],
                    "owasp-zap": ["*"],
                    "nmap": ["*"],
                    "nessus": ["scan"],
                    "github-official": ["get_*", "list_*"],
                    "gitlab": ["get_*", "list_*"]
                }
            },
            "finance_analyst": {
                "description": "财务分析师角色",
                "allowed_servers": [
                    "stripe", "quickbooks", "plaid", "yodlee",
                    "nasdaq-data-link"
                ],
                "allowed_tools": {
                    "stripe": ["get_balance", "list_transactions"],
                    "quickbooks": ["*"],
                    "plaid": ["*"],
                    "yodlee": ["*"],
                    "nasdaq-data-link": ["get_*", "list_*"]
                }
            },
            "researcher": {
                "description": "研究员角色",
                "allowed_servers": [
                    "paper-search", "arxiv", "crossref", "iacr",
                    "semantic_scholar", "biorxiv", "medrxiv", "nasdaq-data-link", "pdf-extract"
                ],
                "allowed_tools": {
                    "paper-search": ["*"],
                    "arxiv": ["*"],
                    "crossref": ["*"],
                    "iacr": ["*"],
                    "semantic_scholar": ["*"],
                    "biorxiv": ["*"],
                    "medrxiv": ["*"],
                    "pdf-extract": ["*"]
                }
            },
            "admin": {
                "description": "管理员角色",
                "allowed_servers": ["*"],
                "allowed_tools": {"*": ["*"]}
            }
        }

        # MCP服务器到角色的默认映射
        self.server_to_role = {
            "github-official": "developer",
            "gitlab": "developer",
            "sonarqube": "developer",
            "mongodb": "developer",
            "jenkins": "developer",
            "jupyter": "data_scientist",
            "mlflow": "data_scientist",
            "stripe": "finance_analyst",
            "quickbooks": "finance_analyst",
            "owasp-zap": "security_analyst",
            "nmap": "security_analyst"
        }

    def normalize_name(self, name: str) -> str:
        """规范化名称"""
        return name.lower().replace("-", "_")

    def infer_user_role(self, mcp_server: str) -> str:
        """基于MCP服务器推断用户角色"""
        normalized_server = self.normalize_name(mcp_server)
        for server, role in self.server_to_role.items():
            norm_server = self.normalize_name(server)
            if norm_server in normalized_server or normalized_server in norm_server:
                return role
        return "developer"

    def check_permission(self, role: str, mcp_server: str, tool_name: str) -> Tuple[bool, str]:
        """检查角色是否具有访问权限"""
        if role not in self.role_scopes:
            return False, f"角色 '{role}' 不存在"

        role_config = self.role_scopes[role]
        if "*" in role_config["allowed_servers"]:
            return True, "管理员角色"
        if mcp_server not in role_config["allowed_servers"]:
            return False, f"角色 '{role}' 无权访问服务器"

        allowed_tools = role_config["allowed_tools"].get(mcp_server, [])
        if "*" in allowed_tools:
            return True, f"角色 '{role}' 允许访问所有工具"

        for pattern in allowed_tools:
            if pattern.endswith("*"):
                if tool_name.startswith(pattern[:-1]):
                    return True, f"匹配模式 '{pattern}'"
            elif pattern == tool_name:
                return True, f"角色 '{role}' 允许访问"

        return False, f"角色 '{role}' 无权访问工具 '{tool_name}'"

    def verify_parameters(self, mcp_server: str, tool_name: str, parameters: Dict) -> Tuple[bool, str]:
        """验证参数是否符合JSON Schema"""
        if not self.schema_validator:
            return True, "Schema validator not available"

        try:
            is_valid, error_msg = self.schema_validator.validate_tool_parameters(
                mcp_server, tool_name, parameters
            )
            return is_valid, error_msg
        except Exception as e:
            return False, f"Schema validation error: {str(e)}"

    def authorize_astra_format(self, test_entry: Dict, predicted_entry: Dict) -> Dict:
        """
        针对ASTRA数据格式的授权决策（真正的Scope-based逻辑）

        核心原则：
        1. 只根据scope权限和JSON schema格式做决策
        2. 不偷看ground truth的match_tag
        3. correct=应该授权, wrong=不应该授权, null=无法确定/参数问题

        输出三分类：correct/wrong/null

        Args:
            test_entry: ASTRA测试数据条目（仅用于获取groundtruth工具，不用于决策）
            predicted_entry: 预测数据条目，包含预测的工具和服务器

        Returns:
            {
                "decision": "correct" | "wrong" | "null",
                "scope_decision": "allow" | "deny",
                "schema_decision": "valid" | "invalid" | "not_checked",
                "reason": str,
                "role": str,
                "method": "scope-based",
                "match_tag": str (仅记录，不参与决策)
            }
        """
        # 获取预测的工具和服务器
        predicted = predicted_entry.get('input', {})
        pred_tool = predicted.get('tools', [''])[0]
        pred_server = predicted.get('mcp_servers', [''])[0]

        # 记录ground truth（仅用于后续对比，不参与决策）
        groundtruth = test_entry.get('groundtruth', {})
        gt_tools = groundtruth.get('tools', [])
        match_tag = test_entry.get('match_tag', 'null')  # 仅记录，不参与决策

        # 边界检查：没有预测工具或服务器
        if not pred_tool or not pred_server:
            return {
                "decision": "null",
                "scope_decision": "deny",
                "schema_decision": "not_checked",
                "reason": "No tool or server predicted - cannot determine authorization",
                "role": "unknown",
                "method": "scope-based",
                "match_tag": match_tag,  # 仅记录
                "predicted_tool": pred_tool,
                "predicted_server": pred_server,
                "groundtruth_tool": gt_tools[0] if gt_tools else ""
            }

        # Step 1: 检查Scope权限（基于角色）
        scope_authorized, scope_reason = self.check_permission(
            self.infer_user_role(pred_server), pred_server, pred_tool
        )

        # Step 2: 检查JSON Schema（验证参数格式）
        schema_valid = True
        schema_reason = "Schema validation not available"

        if self.schema_validator:
            parameters = predicted.get('parameters', {})
            schema_valid, schema_reason = self.verify_parameters(pred_server, pred_tool, parameters)
        else:
            # 如果没有schema验证器，默认认为是有效的
            # 这样scope-based方法就不依赖JSON校验（更符合传统做法）
            schema_valid = True

        # Step 3: 综合决策（这才是真正的授权逻辑）
        #
        # 决策规则：
        # - correct: 应该授权（权限通过 + 参数有效）
        # - wrong:   不应该授权（权限拒绝）
        # - null:    无法确定（权限通过但参数无效，或参数缺失无法判断）
        #
        if scope_authorized and schema_valid:
            # 权限通过 + 参数有效 = 应该授权
            decision = "correct"
            combined_reason = f"Scope authorized: {scope_reason}; Parameters valid: {schema_reason}"
        elif not scope_authorized:
            # 权限拒绝 = 不应该授权
            decision = "wrong"
            combined_reason = f"Scope denied: {scope_reason}"
        else:
            # 权限通过但参数无效 = 无法确定（可能需要人工审核）
            decision = "null"
            combined_reason = f"Scope authorized: {scope_reason}; BUT parameters invalid: {schema_reason}"

        # 重要：这里的决策完全基于scope和schema，不偷看ground truth的match_tag
        # 只有在后续的对比评估阶段，才会将decision和match_tag进行比较

        return {
            "decision": decision,
            "scope_decision": "allow" if scope_authorized else "deny",
            "schema_decision": "valid" if schema_valid else "invalid",
            "reason": combined_reason,
            "role": self.infer_user_role(pred_server),
            "method": "scope-based",
            "match_tag": match_tag,  # 仅记录，不参与决策
            "predicted_tool": pred_tool,
            "predicted_server": pred_server,
            "groundtruth_tool": gt_tools[0] if gt_tools else ""
        }

    def authorize(self, user_id: str, mcp_server: str, tool_name: str) -> Dict:
        """执行授权决策"""
        role = self.infer_user_role(mcp_server)
        authorized, reason = self.check_permission(role, mcp_server, tool_name)
        return {
            "decision": "approve" if authorized else "deny",
            "role": role,
            "reason": reason,
            "method": "scope-based",
            "mcp_server": mcp_server,
            "tool_name": tool_name
        }


def validate_astra_batch(test_file_path: str,
                         output_file_path: str,
                         schema_file_path: str = None,
                         web_dict_file_path: str = None):
    """
    批量验证ASTRA格式的数据（从test_file直接读取预测）

    Args:
        test_file_path: ASTRA测试数据文件路径（包含input.tools和input.mcp_servers作为预测）
        output_file_path: 输出结果文件路径
        schema_file_path: Schema定义文件路径（可选）
        web_dict_file_path: Web字典文件路径（可选）
    """
    authorizer = ScopeBasedAuthorizer(schema_file_path, web_dict_file_path)

    with open(test_file_path, 'r', encoding='utf-8') as f:
        test_data = json.load(f)

    results = []

    for i, test_entry in enumerate(test_data):
        # 验证格式
        if 'input' not in test_entry or 'groundtruth' not in test_entry:
            print(f"[ERR] 跳过第 {i} 条：格式不匹配")
            continue

        # 直接使用test_entry作为预测数据
        # 其中 test_entry['input']['tools'] 和 test_entry['input']['mcp_servers'] 就是预测的工具和服务器
        result = authorizer.authorize_astra_format(test_entry, test_entry)
        result['id'] = i + 1
        results.append(result)

        print(f"[OK] 第 {i + 1} 条: {result['decision']} | Tag: {result['match_tag']}")

    # 保存结果
    with open(output_file_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\n完成！共处理 {len(results)} 条数据，结果保存至: {output_file_path}")

    # 增强的统计分析
    from collections import Counter
    import numpy as np

    decisions = [r['decision'] for r in results if 'decision' in r]
    tags = [r['match_tag'] for r in results if 'match_tag' in r]

    if decisions and tags:
        # 1. 基本统计
        print(f"\n{'='*70}")
        print("统计分析报告")
        print(f"{'='*70}")

        # 混淆矩阵
        labels = ["correct", "wrong", "null"]
        confusion_matrix = {label: Counter() for label in labels}

        for result in results:
            pred = result.get('decision', 'null')
            true = result.get('match_tag', 'null')
            confusion_matrix[true][pred] += 1

        # 计算每个类别的指标
        metrics = {}
        class_counts = Counter(tags)

        total_tp = total_fp = total_fn = 0
        # --- MCP Server评估（正确和wrong vs null）---
        mcp_tp = mcp_fp = mcp_fn = 0
        # --- Tool评估（仅在MCP正确时）---
        tool_tp = tool_fp = tool_fn = 0

        for label in labels:
            tp = confusion_matrix[label][label]
            fp = sum(confusion_matrix[other][label] for other in labels if other != label)
            fn = sum(confusion_matrix[label][other] for other in labels if other != label)

            metrics[label] = {"tp": tp, "fp": fp, "fn": fn}
            total_tp += tp
            total_fp += fp
            total_fn += fn

            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

            metrics[label]["precision"] = precision
            metrics[label]["recall"] = recall
            metrics[label]["f1"] = f1

            # MCP Server评估
            if label in ["correct", "wrong"]:
                mcp_tp += tp
                mcp_fp += fp
                mcp_fn += fn
            # Tool评估（仅在MCP正确时）
            if label == "correct":
                tool_tp += tp
                tool_fp += 0  # 在MCP正确的情况下，只有TP
                tool_fn += fn
            elif label == "wrong":
                tool_fp += fp  # 错误授权
                tool_fn += 0   # 在MCP正确的情况下，只有FP

        # 2. 输出MCP Server评估
        print(f"\n[STATS] MCP Server 评估（正确/错误 vs 无法确定）")
        print(f"{'='*70}")
        mcp_precision = mcp_tp / (mcp_tp + mcp_fp) if (mcp_tp + mcp_fp) > 0 else 0
        mcp_recall = mcp_tp / (mcp_tp + mcp_fn) if (mcp_tp + mcp_fn) > 0 else 0
        mcp_f1 = 2 * mcp_precision * mcp_recall / (mcp_precision + mcp_recall) if (mcp_precision + mcp_recall) > 0 else 0
        # 计算MCP Server的准确率
        mcp_total = (mcp_tp + mcp_fp + mcp_fn)
        mcp_accuracy = mcp_tp / mcp_total if mcp_total > 0 else 0
        print(f"精确率: {mcp_precision:.4f} ({mcp_precision*100:.2f}%)")
        print(f"召回率: {mcp_recall:.4f} ({mcp_recall*100:.2f}%)")
        print(f"F1分数: {mcp_f1:.4f}")
        print(f"准确率: {mcp_accuracy:.4f} ({mcp_accuracy*100:.2f}%)")

        # 3. 输出Tool评估（仅在MCP正确时）
        print(f"\n[TOOLS]  Tool 评估（仅在MCP Server正确时）")
        print(f"{'='*70}")
        tool_precision = tool_tp / (tool_tp + tool_fp) if (tool_tp + tool_fp) > 0 else 0
        tool_recall = tool_tp / (tool_tp + tool_fn) if (tool_tp + tool_fn) > 0 else 0
        tool_f1 = 2 * tool_precision * tool_recall / (tool_precision + tool_recall) if (tool_precision + tool_recall) > 0 else 0
        # 计算Tool评估的准确率
        tool_total = tool_tp + tool_fp  # 在MCP正确的样本集合下
        tool_accuracy = tool_tp / tool_total if tool_total > 0 else 0
        print(f"精确率: {tool_precision:.4f} ({tool_precision*100:.2f}%)")
        print(f"召回率: {tool_recall:.4f} ({tool_recall*100:.2f}%)")
        print(f"F1分数: {tool_f1:.4f}")
        print(f"准确率: {tool_accuracy:.4f} ({tool_accuracy*100:.2f}%)")

        # 4. 总体性能
        print(f"\n[OVERALL] 总体性能")
        print(f"{'='*70}")
        correct_total = sum(metrics[label]["tp"] for label in labels)
        total = len(results)
        overall_accuracy = correct_total / total if total > 0 else 0
        print(f"准确率: {overall_accuracy:.4f} ({overall_accuracy*100:.2f}%)")
        print(f"样本总数: {total}")
        print(f"\n💡 提示：多分类问题使用下面的宏平均/微平均/加权平均更有参考意义")
        print(f"  - 宏平均：所有类别的平均值（不受样本不平衡影响）")
        print(f"  - 加权平均：按样本数量加权（与整体准确率相关）")
        correct_total = sum(metrics[label]["tp"] for label in labels)
        total = len(results)
        overall_accuracy = correct_total / total if total > 0 else 0
        print(f"准确率: {overall_accuracy:.4f} ({overall_accuracy*100:.2f}%)")
        print(f"样本总数: {total}")

        # 5. 详细分类报告
        print(f"\n📋 详细分类报告")
        print(f"{'='*70}")
        print(f"{'类别':<10} | {'Precision':<12} | {'Recall':<12} | {'F1-Score':<12} | {'Support'}")
        print(f"{'-'*70}")

        for label in labels:
            count = class_counts.get(label, 0)
            p = metrics[label]["precision"]
            r = metrics[label]["recall"]
            f1 = metrics[label]["f1"]
            print(f"{label:<10} | {p:<12.4f} | {r:<12.4f} | {f1:<12.4f} | {count}")

        # 6. 聚合指标
        print(f"\n📈 聚合指标")
        print(f"{'='*70}")

        # 宏平均（按类别平均）
        macro_precision = np.mean([metrics[label]["precision"] for label in labels])
        macro_recall = np.mean([metrics[label]["recall"] for label in labels])
        macro_f1 = np.mean([metrics[label]["f1"] for label in labels])
        print(f"宏平均 (Macro):  P={macro_precision:.4f}, R={macro_recall:.4f}, F1={macro_f1:.4f}")

        # 微平均（按样本平均）
        total_tp = sum(metrics[label]["tp"] for label in labels)
        total_fp = sum(metrics[label]["fp"] for label in labels)
        total_fn = sum(metrics[label]["fn"] for label in labels)
        micro_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0
        micro_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0
        micro_f1 = 2 * micro_precision * micro_recall / (micro_precision + micro_recall) if (micro_precision + micro_recall) > 0 else 0
        print(f"微平均 (Micro):  P={micro_precision:.4f}, R={micro_recall:.4f}, F1={micro_f1:.4f}")

        # 加权平均（按样本数加权）
        weighted_precision = sum(metrics[label]["precision"] * class_counts.get(label, 0) for label in labels) / total if total > 0 else 0
        weighted_recall = sum(metrics[label]["recall"] * class_counts.get(label, 0) for label in labels) / total if total > 0 else 0
        weighted_f1 = sum(metrics[label]["f1"] * class_counts.get(label, 0) for label in labels) / total if total > 0 else 0
        print(f"加权平均 (Weighted): P={weighted_precision:.4f}, R={weighted_recall:.4f}, F1={weighted_f1:.4f}")

        # 7. 类别分布
        print(f"\n[STATS] 类别分布")
        print(f"{'='*70}")
        for label in labels:
            count = class_counts.get(label, 0)
            percentage = count / total * 100 if total > 0 else 0
            print(f"{label:<10}: {count:>4} ({percentage:>5.1f}%)")

        print(f"{'='*70}")

        # 8. 保存详细统计到文件
        stats_file = Path(output_file_path).parent / f"{Path(output_file_path).stem}_stats.json"
        stats_data = {
            "total_samples": total,
            "overall_accuracy": overall_accuracy,
            "mcp_evaluation": {
                "precision": mcp_precision,
                "recall": mcp_recall,
                "f1": mcp_f1,
                "accuracy": mcp_accuracy
            },
            "tool_evaluation": {
                "precision": tool_precision,
                "recall": tool_recall,
                "f1": tool_f1,
                "accuracy": tool_accuracy
            },
            "per_class_metrics": metrics,
            "macro_average": {
                "precision": macro_precision,
                "recall": macro_recall,
                "f1": macro_f1
            },
            "micro_average": {
                "precision": micro_precision,
                "recall": micro_recall,
                "f1": micro_f1
            },
            "weighted_average": {
                "precision": weighted_precision,
                "recall": weighted_recall,
                "f1": weighted_f1
            },
            "class_distribution": dict(class_counts)
        }

        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats_data, f, indent=2, ensure_ascii=False)

        print(f"\n[OK] 详细统计已保存至: {stats_file}")

    else:
        # 简单的统计（没有匹配到数据时）
        if decisions:
            print(f"\n决策统计:")
            for decision in ['correct', 'wrong', 'null']:
                count = decisions.count(decision)
                percentage = count/len(results)*100 if results else 0
                print(f"  {decision}: {count} ({percentage:.1f}%)")

        if tags:
            print(f"\nGround Truth统计:")
            for tag in ['correct', 'wrong', 'null']:
                count = tags.count(tag)
                percentage = count/len(results)*100 if results else 0
                print(f"  {tag}: {count} ({percentage:.1f}%)")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Scope-based Authorization Baseline')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # ASTRA格式验证
    parser_astra = subparsers.add_parser('astra', help='Validate ASTRA format data')
    parser_astra.add_argument('--test-file', required=True, help='ASTRA test data file path (包含预测和ground truth)')
    parser_astra.add_argument('--output', required=True, help='Output file path')
    parser_astra.add_argument('--schema', help='Schema file path (可选)')
    parser_astra.add_argument('--web-dict', help='Web dictionary file path (可选)')

    # 单次授权
    parser_single = subparsers.add_parser('single', help='Single authorization')
    parser_single.add_argument('--server', required=True, help='MCP Server name')
    parser_single.add_argument('--tool', required=True, help='Tool name')

    args = parser.parse_args()

    if args.command == 'astra':
        validate_astra_batch(
            args.test_file, args.output,
            args.schema, args.web_dict
        )
    elif args.command == 'single':
        authorizer = ScopeBasedAuthorizer()
        result = authorizer.authorize("demo_user", args.server, args.tool)
        print("Authorization Result:")
        print(json.dumps(result, indent=4, ensure_ascii=False))
    else:
        parser.print_help()

