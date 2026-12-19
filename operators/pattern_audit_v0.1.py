# -*- coding: utf-8 -*-
"""Pattern Audit v0.1 — 句式表覆盖审计组合件（模式层第三件）

定位：范式规则层扩展。把已入仓的 pattern_modes（封闭五模式句式表）做成
批次审计：给定文本列表，产出机器可读的覆盖报告——命中分布、多命中与
具体先行裁决、未命中清单。本件只做已 declare 口径的机械组合与统计，
不新增任何模式、迁移或语义规则；触发正则逐字取自 pattern_modes 在册
定义（describe 只读快照），识别优先级沿用其 _MATCH_ORDER 口径
（具体先行：M2 先于 M1，M3/M4/M5 固定短语先于 M1 宽句式）。

审计口径（机械统计，非新规则）：
  文本命中恰一模式   → 计入 matched[mode_id]；
  文本命中多个模式   → 计入 multi（列出全部命中 id 与按优先级裁决结果）；
  文本无命中         → 计入 unmatched（原样列出，供句式表覆盖缺口分析）；
  非字符串条目       → 计入 invalid（fail-closed，不抛错不静默丢弃）。
fail-closed：输入非列表一律拒绝。

自测五组：
  T1  组合封闭（模式集与触发正则逐字等于 pattern_modes 在册口径）
  T2  已知语料命中分布逐项核对（M1–M5 各一正例＋一未命中）
  T3  多命中裁决（「物壮则老，谓之不道」归 M3、「为而不争」归 M2）
  T4  报告 JSON 可序列化且往返恒等
  T5  fail-closed（非列表输入全拒绝；非字符串条目计入 invalid）
"""

import importlib.util
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"


def _load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_modes = _load("pattern_modes_v0.1.py")

# 触发正则与识别顺序逐字取自 pattern_modes 在册口径（只读，不改动）。
_ORDER = tuple(_modes._MATCH_ORDER)
_COMPILED = {mid: re.compile(_modes.describe(mid)["trigger"]) for mid in _ORDER}


def _hits(text):
    """文本 → 按识别顺序的全部命中模式 id 列表。"""
    return [mid for mid in _ORDER if _COMPILED[mid].search(text)]


def audit(texts):
    """文本列表 → 覆盖报告 dict（JSON 可序列化）。

    报告字段：
      total      条目总数
      matched    {模式 id: 恰命中该模式的条数}
      multi      多命中条目 [{text, hits, resolved}]（resolved＝优先级裁决）
      unmatched  未命中文本列表
      invalid    非字符串条目 [{index, kind}]
    texts 非列表 raise ValueError（fail-closed）。
    """
    if not isinstance(texts, list):
        raise ValueError(f"输入须为文本列表，实得 {type(texts).__name__}")
    matched = {mid: 0 for mid in _ORDER}
    multi, unmatched, invalid = [], [], []
    for i, text in enumerate(texts):
        if not isinstance(text, str) or not text:
            invalid.append({"index": i, "kind": type(text).__name__})
            continue
        hits = _hits(text)
        if not hits:
            unmatched.append(text)
        elif len(hits) == 1:
            matched[hits[0]] += 1
        else:
            multi.append({"text": text, "hits": hits, "resolved": hits[0]})
    return {
        "total": len(texts),
        "matched": matched,
        "multi": multi,
        "unmatched": unmatched,
        "invalid": invalid,
    }


# ---------------------------------------------------------------------------
# 回归语料（基座经文样本，口径同 pattern_modes 自测正例＋未命中抽样）。
# ---------------------------------------------------------------------------

CORPUS_V01 = [
    "不争",                       # M1
    "无为",                       # M1
    "为而不争",                   # M2（内含「不争」，具体先行归 M2）
    "物壮则老",                   # M3
    "渊兮似万物之宗",             # M4
    "受国之垢，是谓社稷主",       # M5
    "后其身而身先",               # M5
    "上善若水",                   # 未命中
    "千里之行始于足下",           # 未命中
    "物壮则老，谓之不道",         # 多命中 M3+M1，裁决 M3
]

_EXPECT_MATCHED = {"M1": 2, "M2": 1, "M3": 1, "M4": 1, "M5": 2}
_EXPECT_MULTI_RESOLVED = [("物壮则老，谓之不道", "M3")]
# 「为而不争」不构成多命中：M1 触发式自带 (?<!而) 负向断言，在册口径下仅命中 M2。


def _run_selftest():
    failures = []

    # T1 组合封闭：模式集与触发正则逐字等于 pattern_modes 在册口径
    ok = sorted(_COMPILED) == ["M1", "M2", "M3", "M4", "M5"] and all(
        _COMPILED[mid].pattern == _modes.describe(mid)["trigger"] for mid in _ORDER
    )
    if not ok:
        failures.append("T1 组合封闭不符")

    # T2 已知语料命中分布逐项核对
    report = audit(CORPUS_V01)
    if report["matched"] != _EXPECT_MATCHED:
        failures.append(f"T2 命中分布 {report['matched']} ≠ {_EXPECT_MATCHED}")
    if report["unmatched"] != ["上善若水", "千里之行始于足下"]:
        failures.append(f"T2 未命中清单不符: {report['unmatched']}")
    if report["invalid"] or report["total"] != len(CORPUS_V01):
        failures.append(f"T2 总数/invalid 不符: {report['total']}/{report['invalid']}")
    # 逐条与 pattern_modes.match 一致（审计裁决不偏离在册识别口径）
    for text in CORPUS_V01:
        if _modes.match(text) != (_hits(text)[0] if _hits(text) else None):
            failures.append(f"T2 识别口径偏离: {text!r}")

    # T3 多命中裁决：具体先行逐字核对
    got = [(m["text"], m["resolved"]) for m in report["multi"]]
    if got != _EXPECT_MULTI_RESOLVED:
        failures.append(f"T3 多命中裁决 {got} ≠ {_EXPECT_MULTI_RESOLVED}")
    if any(m["hits"][0] != m["resolved"] for m in report["multi"]):
        failures.append("T3 resolved 非首命中")

    # T4 报告 JSON 可序列化且往返恒等
    if json.loads(json.dumps(report, ensure_ascii=False)) != report:
        failures.append("T4 JSON 往返不等")

    # T5 fail-closed：非列表输入全拒绝；非字符串条目计入 invalid
    for bad in [None, "不争", 42, ("不争",), {"t": "不争"}]:
        try:
            audit(bad)
            failures.append(f"T5 非列表输入 {bad!r} 未拒绝")
        except ValueError:
            pass
    r = audit(["不争", None, 42, "", "上善若水"])
    if [e["index"] for e in r["invalid"]] != [1, 2, 3] or r["matched"]["M1"] != 1:
        failures.append(f"T5 invalid 口径不符: {r['invalid']}")

    if failures:
        for f in failures:
            print("FAIL:", f)
        raise SystemExit(1)
    print(f"ALL_GREEN pattern_audit {VERSION}: T1-T5 passed, corpus={report['total']}")


if __name__ == "__main__":
    _run_selftest()
