#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""三态衔接 v0.1（Verdict Bridge）。

把执行裁决三态接入三值真值空间，作为范式规则层的第一件算子：
裁决 → 中文范式名 → 三值维度值，封闭映射、双向可查、fail-closed。

- DONE（成）→ 行 → 2（阳：成而显发，演化外向）
- FAIL（败）→ 悖 → 0（阴：败而敛藏，归无守静）
- HALTED（止）→ 閟 → 1（中：止而守中，悬待再起）

只依赖同目录 ternary_space_v0.1.py 的验真与规范串实现。
本件只做「裁决 ↔ 三值」的封闭衔接，不裁决执行本身；
裁决从哪来、动作是否执行，由调用方既有闸门负责。

纯标准库；自测：python3 verdict_bridge_v0.1.py
"""

import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"


def _load_ternary_space():
    path = os.path.join(HERE, "ternary_space_v0.1.py")
    spec = importlib.util.spec_from_file_location("_firehd_ternary_space", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_ts = _load_ternary_space()

# 封闭映射表：裁决 → (范式名, 三值)。扩展属改写本表，不在调用路径临场新增。
_BRIDGE = {
    "DONE": ("行", 2),
    "FAIL": ("悖", 0),
    "HALTED": ("閟", 1),
}
_BY_TRIT = {trit: (verdict, zh) for verdict, (zh, trit) in _BRIDGE.items()}


def bridge(verdict):
    """裁决 → {"verdict", "zh", "trit"}。未知裁决 fail-closed。"""
    if not isinstance(verdict, str) or verdict not in _BRIDGE:
        raise ValueError(
            f"未知裁决: {verdict!r}（合法裁决为封闭集 "
            f"{sorted(_BRIDGE)}，不临场扩展）"
        )
    zh, trit = _BRIDGE[verdict]
    return {"verdict": verdict, "zh": zh, "trit": trit}


def verdict_of(trit):
    """三值 → {"verdict", "zh"}。越界值 fail-closed。"""
    if trit not in _BY_TRIT:
        raise ValueError(f"三值越界: {trit!r}（合法 0/1/2）")
    verdict, zh = _BY_TRIT[trit]
    return {"verdict": verdict, "zh": zh}


def stamp(state, verdict, dim=3):
    """把裁决写入状态的指定维（默认第 4 维真值轴），返回新状态。

    原状态不变；裁决与维度均 fail-closed 校验。
    """
    state = _ts.validate(state)
    if not isinstance(dim, int) or not 0 <= dim < _ts.DIM:
        raise ValueError(f"维度越界: {dim!r}（合法 0..{_ts.DIM - 1}）")
    trit = bridge(verdict)["trit"]
    return state[:dim] + (trit,) + state[dim + 1:]


def extract(state, dim=3):
    """读出状态指定维上的裁决。状态合法即必有裁决（三值全覆盖）。"""
    state = _ts.validate(state)
    if not isinstance(dim, int) or not 0 <= dim < _ts.DIM:
        raise ValueError(f"维度越界: {dim!r}（合法 0..{_ts.DIM - 1}）")
    return verdict_of(state[dim])


def coverage():
    """衔接封闭性：裁决 3 态 × 三值 3 态，一一对应。"""
    return {
        "verdicts": len(_BRIDGE),
        "trits": len(_BY_TRIT),
        "bijection": len(_BRIDGE) == len(_BY_TRIT) == 3,
    }


def _self_test():
    # T1 封闭映射：3 裁决 ↔ 3 三值，一一对应且方向一致
    cov = coverage()
    assert cov == {"verdicts": 3, "trits": 3, "bijection": True}, cov
    assert bridge("DONE") == {"verdict": "DONE", "zh": "行", "trit": 2}
    assert bridge("FAIL") == {"verdict": "FAIL", "zh": "悖", "trit": 0}
    assert bridge("HALTED") == {"verdict": "HALTED", "zh": "閟", "trit": 1}
    for verdict in _BRIDGE:
        b = bridge(verdict)
        assert verdict_of(b["trit"])["verdict"] == verdict

    # T2 往返：verdict → trit → verdict 恒等；trit → verdict → trit 恒等
    for verdict in _BRIDGE:
        assert verdict_of(bridge(verdict)["trit"])["verdict"] == verdict
    for trit in (0, 1, 2):
        assert bridge(verdict_of(trit)["verdict"])["trit"] == trit

    # T3 fail-closed：未知裁决与越界三值全拒绝
    for bad_v in ("PARTIAL", "done", "", None, 2):
        try:
            bridge(bad_v)
        except ValueError:
            pass
        else:
            raise AssertionError(f"未知裁决未被拒绝: {bad_v!r}")
    for bad_t in (3, -1, "2", None):
        try:
            verdict_of(bad_t)
        except ValueError:
            pass
        else:
            raise AssertionError(f"越界三值未被拒绝: {bad_t!r}")

    # T4 与三值空间衔接：stamp 后 canonical 可解析，extract 还原裁决
    state = _ts.from_canonical("T|0120")
    stamped = stamp(state, "DONE")
    assert stamped == (0, 1, 2, 2)
    assert _ts.canonical(stamped) == "T|0122"
    assert extract(stamped)["verdict"] == "DONE"
    assert extract(_ts.from_canonical(_ts.canonical(stamped)))["verdict"] == "DONE"
    assert stamp((2, 2, 2, 2), "FAIL", dim=0) == (0, 2, 2, 2)

    # T5 非法输入全拒绝：坏状态、坏维度、stamp/extract 双向
    for bad_call in (
        lambda: stamp((0, 0, 0), "DONE"),
        lambda: stamp((0, 0, 0, 3), "DONE"),
        lambda: stamp((0, 0, 0, 0), "MAYBE"),
        lambda: stamp((0, 0, 0, 0), "DONE", dim=4),
        lambda: extract((0, 0, 0, 0), dim=-1),
        lambda: extract("T|0000"),
    ):
        try:
            bad_call()
        except ValueError:
            pass
        else:
            raise AssertionError("非法输入未被拒绝")

    print("ALL_GREEN: verdict_bridge_v0.1 (DONE/FAIL/HALTED -> xing/bei/bi "
          "-> trits 2/0/1, closed bijection, fail-closed)")


if __name__ == "__main__":
    _self_test()
