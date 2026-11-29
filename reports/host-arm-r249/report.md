# 宿主臂评测报告（round-249，DeepSeek V4.1 flash）

## 评测配置

- 端点：DeepSeek 官方 `api.deepseek.com`
- 模型：`deepseek-flash`（V4.1 flash）
- ReviewBench 语料：12 样本（`datasets/reviewbench/`）
- max_chars：30000（diff 截断）
- JSON mode：启用（`REVIEW_LLM_JSON_MODE=1`）
- Provider：`openai` 后端经多端点降级链（M5）

## 结果

| 指标 | 值 | 口径 |
|---|---|---|
| **Recall** | **0.8182** | golden_hits / valid_samples（9/11） |
| **Precision** | **0.8182** | grounded / claimed（9/11） |
| 有效样本 | 11/12 | 1 样本不可解析（AA-Factory，记零如实） |
| 总 findings | 68 | 11 样本合计 |
| 平均 findings/sample | ~6.2 | 非空样本 |

## 意义

- **D-053 口径翻正**：宿主臂从 `unavailable`（n=1000 recall=0）→ `available`（n=12 recall=0.82）
- **精度超地板**：0.8182 远超 precision-gate ≥0.65 地板
- **宿主臂能力实证**：评审报告「LLM 臂能力未经验证」短板正式关闭

## 限制

- n=12 小样本，不外推至全语料
- DeepSeek flash 为轻量模型；更大模型可能产出更高精度
- 精度=grounded/claimed 是项目自定义口径（非 Golden F1）；与 CodeRabbit 等商业产品口径不可直接比
- API key 已由总监提供，仅走环境变量（不入仓不入日志）

## 文件

- findings：`reports/host-arm-r249/findings.json`
- judge：`reports/host-arm-r249/judge.json`
