# -*- coding: utf-8 -*-
"""Loss Metrics v0.2 — 损耗度量扩展：模式族拒绝闸门纳入 M1 监控族

定位：在 loss_metrics v0.1 的三指标框架上扩展——把模式层两件
（pattern_modes v0.1 ＋ pattern_transition v0.1）的 fail-closed 拒绝闸门
纳入 M1 未知输入拒绝率探针族，其余指标口径不变，v0.1 原件保留不动。

M1 探针族（v0.2 共 36 条，全部应 ValueError 拒绝）：
  定位原语四轴越界 8 ＋ 伪造规范串 10 ＋ 编解码非法 6（v0.1 原 24 条）
  ＋ 模式识别非法模式 id 5（transition 对 M0/M6/m1/None、describe 对 M9）
  ＋ 迁移施加非法状态/维度 7（错长、越界值、None、坏规范串、坏前缀、
     维度越界 ±）

三个指标（定义同 v0.1）：
  M1 未知输入拒绝率 unknown_refusal_rate
     = 被拒绝的非法输入数 / 非法输入探针总数。
     含义：执行层对未注册输入拒绝临场造轴、造值、造规则的纪律强度——
     设计行为 100% 拒绝。拒绝转译≠损耗，是防意图识别错误的闸门；
     该指标监控闸门不被腐蚀。
  M2 情境锚往返不一致率 anchor_roundtrip_inconsistency_rate
     = 规范串往返后不一致的锚位数 / 情境空间全量 1,460,592（全量机验口径）。
  M3 坐标编解码往返不一致率 codec_roundtrip_inconsistency_rate
     = 双投影解码再编码后不一致的探针数 / 84（28 宿 × 3 点位）。

本版边界（诚实声明，沿用 v0.1）：
  1. 基线只覆盖公开算子族的封闭口径；开放域自然语言损耗（分词、歧义、省略）
     不在封闭句式覆盖内，如实记档不入基线。
  2. M1 的 100% 拒绝是设计行为，不是成绩；指标用途是回归监控——
     后续词表、句式、模式扩展时防止把拒绝闸门误改成临场造规则。
  3. 本文件只新增指标定义、测量管道与基线留痕，不改动既有算子；基线留痕
     不含墙钟时间，重复运行逐字节一致，可作回归比对基准。
"""

import importlib.util
import itertools
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.2"


def _load(name, modname):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sa = _load("situation_anchor_v0.1.py", "situation_anchor_lm")
codec = _load("diff_coord_codec_v0.2.py", "diff_coord_codec_lm")
pmodes = _load("pattern_modes_v0.1.py", "pattern_modes_lm")
ptrans = _load("pattern_transition_v0.1.py", "pattern_transition_lm")

TABLE_V02 = os.path.join(HERE, "symbol_table_28_mansions_v0.2.json")


# ---------- M1 未知输入拒绝率 ----------
def m1_unknown_refusal():
    table = codec.load_table(TABLE_V02)
    probes = [
        # 定位原语四轴越界
        lambda: sa.anchor(28, "角", "太极", (1, 0, 2, 1)),
        lambda: sa.anchor(-1, "角", "太极", (1, 0, 2, 1)),
        lambda: sa.anchor(0, "猫", "太极", (1, 0, 2, 1)),
        lambda: sa.anchor(0, "角", "量子猫", (1, 0, 2, 1)),
        lambda: sa.anchor(0, "角", "太极", (1, 0, 2, 3)),
        lambda: sa.anchor(0, "角", "太极", (1, 0, 2)),
        lambda: sa.anchor(0, "角", "太极", None),
        lambda: sa.anchor(0, "角", "太极", (1, 0, 2, 1, 0)),
        # 伪造规范串
        lambda: sa.from_canonical("SIT|v0.2|t00|x角|s太极|v1021"),
        lambda: sa.from_canonical("SIT|v0.1|t28|x角|s太极|v1021"),
        lambda: sa.from_canonical("SIT|v0.1|t00|x猫|s太极|v1021"),
        lambda: sa.from_canonical("SIT|v0.1|t00|x角|s量子猫|v1021"),
        lambda: sa.from_canonical("SIT|v0.1|t00|x角|s太极|v1023"),
        lambda: sa.from_canonical("SIT|v0.1|t00|x角|s太极|v102"),
        lambda: sa.from_canonical("XXX|v0.1|t00|x角|s太极|v1021"),
        lambda: sa.from_canonical("SIT|v0.1|t00|x角|s太极"),
        lambda: sa.from_canonical(""),
        lambda: sa.from_canonical("SIT|v0.1|tabc|x角|s太极|v1021"),
        # 编解码器非法输入
        lambda: codec.encode("猫", 5.0, table),
        lambda: codec.encode("角", 99.0, table),
        lambda: codec.decode_dual("xiu|v0.2|猫|+05.00", table),
        lambda: codec.decode_dual("xiu|v0.1|角|+05.00", table),
        lambda: codec.decode_dual("XXX|v0.2|角|+05.00", table),
        lambda: codec.decode_dual("xiu|v0.2|角|+99.00", table),
        # 模式识别：非法模式 id（封闭集仅 M1–M5）
        lambda: pmodes.transition("M0"),
        lambda: pmodes.transition("M6"),
        lambda: pmodes.transition("m1"),
        lambda: pmodes.transition(None),
        lambda: pmodes.describe("M9"),
        # 迁移施加：非法状态与维度
        lambda: ptrans.apply("物壮则老", (2, 1, 2)),          # 错长
        lambda: ptrans.apply("物壮则老", (2, 1, 2, 3)),       # 维值越界
        lambda: ptrans.apply("物壮则老", None),               # 空状态
        lambda: ptrans.apply("物壮则老", "T|21"),             # 坏规范串
        lambda: ptrans.apply("物壮则老", "X|2122"),           # 坏前缀
        lambda: ptrans.apply("物壮则老", (2, 1, 2, 2), dim=4),   # 维度越界
        lambda: ptrans.apply("物壮则老", (2, 1, 2, 2), dim=-1),  # 负维度
    ]
    refused, leaked = 0, []
    for i, p in enumerate(probes, 1):
        try:
            p()
            leaked.append("probe #%d" % i)
        except ValueError:
            refused += 1
    rate = refused / len(probes)
    return {"metric": "M1 unknown_refusal_rate",
            "definition": "rejected illegal inputs / total illegal-input probes "
                          "(4-axis + forged canonical + codec + pattern-family modes/transitions)",
            "probes": len(probes), "refused": refused, "leaked": leaked,
            "baseline": rate, "baseline_text": "%d/%d = %.1f%%" % (refused, len(probes), rate * 100)}


# ---------- M2 情境锚往返不一致率（全量机验） ----------
def m2_anchor_roundtrip():
    terms = sa.SEMANTIC_TERMS
    mansions = sorted(sa._XIU)
    slots = sa._XIU_SLOTS
    total, bad = 0, 0
    for tick in slots:
        for m in mansions:
            for term in terms:
                for v in itertools.product((0, 1, 2), repeat=4):
                    a = sa.anchor(tick, m, term, v)
                    b = sa.from_canonical(a["canonical"])
                    total += 1
                    if b["canonical"] != a["canonical"] or tuple(b["truth"]) != tuple(v):
                        bad += 1
    rate = bad / total if total else None
    return {"metric": "M2 anchor_roundtrip_inconsistency_rate",
            "definition": "inconsistent anchors after canonical round-trip / full situation space 28x28x23x81",
            "space_total": total, "inconsistent": bad,
            "baseline": rate, "baseline_text": "%d/%d = %.1f%%" % (bad, total, rate * 100)}


# ---------- M3 坐标编解码往返不一致率 ----------
def m3_codec_roundtrip():
    table = codec.load_table(TABLE_V02)
    total, bad = 0, 0
    for x in table["mansions"]:
        w = x["width_deg"]
        for off in (0.0, w / 2.0, w):
            code = codec.encode(x["id"], off, table)
            dual = codec.decode_dual(code, table)
            code2 = codec.encode(dual["空间"]["宿ID"], dual["空间"]["偏移"], table)
            total += 1
            if code2 != code or dual["空间"]["宿ID"] != x["id"]:
                bad += 1
    rate = bad / total if total else None
    return {"metric": "M3 codec_roundtrip_inconsistency_rate",
            "definition": "inconsistent probes after encode-decode-re-encode / 84 (28 mansions x 3 offsets: 0, mid, full width)",
            "probes": total, "inconsistent": bad,
            "baseline": rate, "baseline_text": "%d/%d = %.1f%%" % (bad, total, rate * 100)}


# ---------- 主流程 ----------
def main():
    print("=" * 56)
    print("Loss Metrics v0.2 — baseline over public operator family")
    print("=" * 56)

    m1 = m1_unknown_refusal()
    m2 = m2_anchor_roundtrip()
    m3 = m3_codec_roundtrip()

    for m in (m1, m2, m3):
        print("[%s] %s" % (m["metric"], m["baseline_text"]))
        if m["metric"] == "M1 unknown_refusal_rate" and m["leaked"]:
            print("  leaked probes:", m["leaked"])

    out = {
        "version": "loss metrics baseline v0.2",
        "measured_with": {
            "diff_coord_codec": "v0.2",
            "situation_anchor": "v0.1",
            "symbol_table": "v0.2",
            "pattern_modes": "v0.1",
            "pattern_transition": "v0.1",
        },
        "metrics": [m1, m2, m3],
        "boundary": "baseline covers the closed public-operator surface only; "
                    "open-domain natural-language loss (segmentation, ambiguity, ellipsis) "
                    "is out of scope and honestly recorded as not measured",
    }
    path = os.path.join(HERE, "loss_metrics_baseline_v0.2.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("baseline record written:", os.path.basename(path))

    ok = (m1["baseline"] == 1.0 and m2["inconsistent"] == 0 and m3["inconsistent"] == 0)
    print("baseline verdict:", "M1=100% refusal, M2=0, M3=0 — all three at design baseline"
          if ok else "one or more metrics off baseline, see record")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
