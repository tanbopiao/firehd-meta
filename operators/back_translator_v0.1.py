#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回译分解器 v0.1（Back Translator，28 宿口径）。

把四维三值真值坐标回译为中文宿符与规范中文回译句。
只依赖已公开的 28 宿符号表（symbol_table_28_mansions_v0.2.json）与
同目录 ternary_space_v0.1.py 的验真与规范串实现。

诚实边界：
- 覆盖 28/81：符号表只给 28 个宿符坐标，其余 53 个值未覆盖；
  未覆盖值一律 fail-closed（ValueError），不临场造名。
- 分解深度 1：只给单符链（命中即返回）。多符共振分解依赖
  最小解释器的耦合规则，该口径未公开，本件不涉及。
- 本表给出「分解」（坐标 → 宿符链），不做命名裁决，
  不取代悬枢待名纪律。
- 换表不换值：坐标分配规则随表版本演进，坐标串本身不变。

纯标准库；自测：python3 back_translator_v0.1.py
"""

import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
TABLE_FILE = "symbol_table_28_mansions_v0.2.json"


def _load_ternary_space():
    path = os.path.join(HERE, "ternary_space_v0.1.py")
    spec = importlib.util.spec_from_file_location("_firehd_ternary_space", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_ts = _load_ternary_space()


def _load_table():
    with open(os.path.join(HERE, TABLE_FILE), "r", encoding="utf-8") as f:
        data = json.load(f)
    mapping = {}
    for entry in data["mansions"]:
        trits = entry["trits"]
        if len(trits) != 4 or any(t not in (0, 1, 2) for t in trits):
            raise ValueError(f"表内非法坐标: {entry.get('id')!r} trits={trits!r}")
        key = tuple(trits)
        if key in mapping:
            raise ValueError(f"表内坐标冲突: {entry.get('id')!r} 与 {mapping[key]!r}")
        mapping[key] = entry["id"]
    return mapping


_RESOLVE = _load_table()


def coverage():
    """覆盖统计：表内宿符数 / 81 首全空间。"""
    return {
        "covered": len(_RESOLVE),
        "total": _ts.SIZE,
        "uncovered": _ts.SIZE - len(_RESOLVE),
        "table": TABLE_FILE,
    }


def resolve(value):
    """4-trit 坐标 → 回译结果。

    命中宿符：返回 dict（value / canonical / chain / sentence），
    chain 为单符链，sentence 为「结果为X」式规范中文回译句。
    未覆盖：raise ValueError（fail-closed），不造名。
    """
    value = _ts.validate(value)
    if value not in _RESOLVE:
        cov = coverage()
        raise ValueError(
            f"坐标 {value!r}（{_ts.canonical(value)}）不在 28 宿覆盖内"
            f"（{cov['covered']}/{cov['total']}），未覆盖值不回译"
        )
    name = _RESOLVE[value]
    return {
        "value": value,
        "canonical": _ts.canonical(value),
        "chain": [name],
        "sentence": f"结果为{name}",
    }


def resolve_canonical(code):
    """规范串 T|dddd → 回译结果（经 ternary_space 解析后同 resolve）。"""
    return resolve(_ts.from_canonical(code))


def _self_test():
    # T1 覆盖：28 条互异全可解析；53 个未覆盖如实计入
    cov = coverage()
    assert cov == {"covered": 28, "total": 81, "uncovered": 53,
                   "table": TABLE_FILE}, cov
    seen = set()
    for state in _ts.enumerate_all():
        try:
            r = resolve(state)
        except ValueError:
            continue
        assert r["chain"] == [r["sentence"][len("结果为"):]]
        seen.add(state)
    assert len(seen) == 28 and seen == set(_RESOLVE)

    # T2 往返：表内坐标 resolve → canonical → resolve 恒等
    for state in seen:
        r1 = resolve(state)
        r2 = resolve_canonical(r1["canonical"])
        assert r1 == r2

    # T3 未覆盖 fail-closed（抽样含四角极值与典型中值）
    for bad in [(1, 2, 2, 2), (0, 0, 1, 0), (2, 2, 2, 2), (1, 1, 1, 1)]:
        if bad not in _RESOLVE:
            try:
                resolve(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"未覆盖值未被拒绝: {bad!r}")

    # T4 与 ternary_space 规范串衔接
    r = resolve_canonical("T|0000")
    assert r["value"] == (0, 0, 0, 0) and r["sentence"] == "结果为角"

    # T5 非法输入全拒绝
    for bad in [(0, 0, 0), (0, 0, 0, 3), (0, 0, 0, -1), "T|0000",
                (0, 0, 0, 0, 0), None]:
        try:
            resolve(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"非法输入未被拒绝: {bad!r}")

    print("ALL_GREEN: back_translator_v0.1 (28-mansion scope, "
          f"coverage {cov['covered']}/{cov['total']}, fail-closed on uncovered)")


if __name__ == "__main__":
    _self_test()
