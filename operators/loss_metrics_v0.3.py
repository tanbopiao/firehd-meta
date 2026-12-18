# -*- coding: utf-8 -*-
"""Loss Metrics v0.3 — 损耗度量扩展：改写拒绝率纳入基线（阶段三指标口径补齐）

定位：在 loss_metrics v0.2 的指标框架上新增 M4 改写拒绝率——把「同义改写、
单字变体、语序重排等未注册说法不得被临场模糊匹配」操作化为可机验指标。
至此阶段三损耗度量指标口径（往返不一致率、未知率、改写拒绝率）全部
操作化并有基线留痕。v0.1/v0.2 原件保留不动。

四个指标（定义）：
  M1 未知输入拒绝率 unknown_refusal_rate（口径同 v0.2，探针 36 条）
     = 被拒绝的非法输入数 / 非法输入探针总数。设计行为 100% 拒绝。
  M2 情境锚往返不一致率 anchor_roundtrip_inconsistency_rate（同 v0.1）
     = 规范串往返后不一致的锚位数 / 情境空间全量 1,460,592（全量机验）。
  M3 坐标编解码往返不一致率 codec_roundtrip_inconsistency_rate（同 v0.1）
     = 双投影解码再编码后不一致的探针数 / 84。
  M4 改写拒绝率 paraphrase_refusal_rate（本版新增）
     = 未被误译的改写输入数 / 改写探针总数（近义改写＋单字变体＋语序重排，
       共 14 条：12 条句式识别 match 探针＋2 条迁移施加 apply 探针）。
     含义：未注册说法必须拒译（match 返回 None、apply 不施加），不得临场
     模糊匹配。误译比不执行更危险——损耗的路径是「意图识别错误」，一次
     似是而非的命中会把错误意图写进状态；扩覆盖的正确路径是按基座declare
     注册句式，而不是放宽匹配。设计行为 100% 拒译，指标监控模糊匹配
     不被引入。

本版边界（诚实声明，沿用 v0.2）：
  1. 基线只覆盖公开算子族的封闭口径；开放域自然语言损耗（分词、歧义、省略）
     不在封闭句式覆盖内，如实记档不入基线。
  2. M1/M4 的 100% 是设计行为，不是成绩；指标用途是回归监控——后续句式表、
     词表扩展时防止拒绝闸门被误改成临场造规则或模糊匹配。
  3. 本文件只新增指标定义、测量管道与基线留痕，不改动既有算子；基线留痕
     不含墙钟时间，重复运行逐字节一致，可作回归比对基准。
"""

import importlib.util
import itertools
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.3"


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


# ---------- M1 未知输入拒绝率（口径同 v0.2） ----------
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


# ---------- M2 情境锚往返不一致率（全量机验，口径同 v0.1） ----------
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


# ---------- M3 坐标编解码往返不一致率（口径同 v0.1） ----------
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


# ---------- M4 改写拒绝率（本版新增） ----------
# 改写探针：与在册句式语义相近但均不命中任何注册触发（近义改写／单字变体／
# 语序重排）。设计行为：match 返回 None、apply 不施加——拒译，不模糊匹配。
_PARAPHRASES = [
    "快要老了",                 # 近义改写（物壮则老）
    "壮大之后会衰",
    "事物过于强壮便会衰老",
    "物壮则衰",                 # 单字变体（老→衰）
    "万物由此而生",             # 近义改写（万物之宗）
    "道是万物之源",             # 单字变体（宗→源）
    "在天地之先",               # 语序重排（先于天地）
    "国家受了污垢",             # 近义改写（受国之垢）
    "承受国家的屈辱",
    "把身子放在后面",           # 近义改写（后其身）
    "甘愿处在低处",
    "为着和谐共处",
]


def m4_paraphrase_refusal():
    refused, mistranslated = 0, []
    for text in _PARAPHRASES:
        if pmodes.match(text) is None:
            refused += 1
        else:
            mistranslated.append("match %r -> %s" % (text, pmodes.match(text)))
    apply_probes = 0
    for text in ("物壮则衰", "道是万物之源"):
        state, mid, applied = ptrans.apply(text, (2, 1, 2, 2))
        apply_probes += 1
        if mid is None and applied is False:
            refused += 1
        else:
            mistranslated.append("apply %r -> %s/%s" % (text, mid, applied))
    total = len(_PARAPHRASES) + apply_probes
    rate = refused / total
    return {"metric": "M4 paraphrase_refusal_rate",
            "definition": "untranslated paraphrase inputs / total paraphrase probes "
                          "(near-synonym rewrites, one-char variants, reordered phrasings; "
                          "design behavior: refuse to translate, no fuzzy matching)",
            "probes": total, "refused": refused, "mistranslated": mistranslated,
            "baseline": rate, "baseline_text": "%d/%d = %.1f%%" % (refused, total, rate * 100)}


# ---------- 主流程 ----------
def main():
    print("=" * 56)
    print("Loss Metrics v0.3 — baseline over public operator family")
    print("=" * 56)

    m1 = m1_unknown_refusal()
    m2 = m2_anchor_roundtrip()
    m3 = m3_codec_roundtrip()
    m4 = m4_paraphrase_refusal()

    for m in (m1, m2, m3, m4):
        print("[%s] %s" % (m["metric"], m["baseline_text"]))
        if m["metric"] == "M1 unknown_refusal_rate" and m["leaked"]:
            print("  leaked probes:", m["leaked"])
        if m["metric"] == "M4 paraphrase_refusal_rate" and m["mistranslated"]:
            print("  mistranslated:", m["mistranslated"])

    out = {
        "version": "loss metrics baseline v0.3",
        "measured_with": {
            "diff_coord_codec": "v0.2",
            "situation_anchor": "v0.1",
            "symbol_table": "v0.2",
            "pattern_modes": "v0.1",
            "pattern_transition": "v0.1",
        },
        "metrics": [m1, m2, m3, m4],
        "boundary": "baseline covers the closed public-operator surface only; "
                    "open-domain natural-language loss (segmentation, ambiguity, ellipsis) "
                    "is out of scope and honestly recorded as not measured",
    }
    path = os.path.join(HERE, "loss_metrics_baseline_v0.3.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("baseline record written:", os.path.basename(path))

    ok = (m1["baseline"] == 1.0 and m2["inconsistent"] == 0
          and m3["inconsistent"] == 0 and m4["baseline"] == 1.0)
    print("baseline verdict:", "M1=100% refusal, M2=0, M3=0, M4=100% refusal — all four at design baseline"
          if ok else "one or more metrics off baseline, see record")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
