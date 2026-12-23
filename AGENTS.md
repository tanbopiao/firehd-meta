# AGENTS.md — 给智能体的仓库说明

**firehd-meta**：FireHD 是一套以华夏道统概念体系为语义底座的元体系：文化在此不是包装，而是底座；潜力要兑现，靠的是工程纪律。

## 仓库结构

- `docs/（白皮书与工程化文档）`
- `operators/（可执行算子）`
- `evolution/ ledger/ seeds/`
- `tests/`
- `llms.txt（已有）`

## 常用命令

```bash
# 文档与算子体系仓：阅读 README.md 白皮书结构节；算子在 operators/，规范在 docs/
```

## 自检

```bash
python3 tests/test_evolution.py
```

## 约定

- 修改内容后先跑自检（如有）再提交；自检命令见上。
- 只注入缺失项，已有内容只增不改不删。
- 公开仓不含凭据、内部标识与数据目录；push 前核对 `git status`。

## 给智能体的提示

- 本仓定位与用法以 README 为准；接入步骤见 `docs/agent-setup.md`；声称与对账见 `docs/EVIDENCE.md`。
