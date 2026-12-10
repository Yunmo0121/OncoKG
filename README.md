# OncoKG

[English](#english) · [中文](#中文)

## English

OncoKG is a Python and Neo4j research prototype for retrieving oncology evidence with links back to its sources. The current scope is non-small cell lung cancer (NSCLC) and two EGFR variants, L858R and T790M.

The pipeline matches evidence against synthetic case contexts, flags what needs review, and produces structured JSON or Markdown reports. The offline report is deterministic. The optional live language model integration is still being tested.

This project is for research use only. A context match describes an evidence retrieval rule. Treatment suitability, clinical safety and benchmark performance remain unvalidated.

## 中文

OncoKG 是一个基于 Python 和 Neo4j 的肿瘤证据检索原型，检索结果可以追溯到原始来源。目前聚焦非小细胞肺癌（NSCLC）与 EGFR 的 L858R、T790M 两种变异。

流程用合成病例匹配相关证据、标记需要复核的条目，并生成结构化 JSON 或 Markdown 报告。离线报告可重复生成，在线语言模型仍在联调。

项目仅用于研究。上下文匹配反映的是检索规则的结果。用药适用性、临床安全性和基准表现均有待验证。

## Run locally / 本地运行

Run from the repository root with Python 3. 在仓库根目录使用 Python 3 运行。

```sh
python3 -m venv codes/demo/.venv
source codes/demo/.venv/bin/activate
python -m pip install neo4j
python codes/demo/validate_seed.py
```

Graph-backed workflows need a local Neo4j instance. Some curated evidence and report outputs are excluded from the public repository. Supply the curated inputs before running the following tests or the offline report.

图数据库流程需要本地 Neo4j 实例。部分整理后的证据和报告输出未公开。运行以下测试或离线报告前，需要备齐本地证据文件。

```sh
python codes/demo/test_condition_retrieval.py
python codes/demo/test_safety_triage.py
python codes/demo/test_mock_report.py
python codes/demo/test_llm_report.py

python codes/demo/mock_report.py --offline --case-id SYN-T790M-001 \
  --output docs/results/task06_mock_t790m.json
```

No open-source licence has been granted. 仓库目前未授予开源许可。
