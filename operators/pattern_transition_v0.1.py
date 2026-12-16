# -*- coding: utf-8 -*-
"""Pattern Transition v0.1 — 句式识别与迁移声明的组合件（模式层第二件）

定位：范式规则层扩展。把已入仓的两件算子按各自已declare的口径组合：
pattern_modes（句式 → 模式 id → 迁移声明）× ternary_space（四维三值状态）。
给定一句中文与一个状态，若句式命中且该模式有基座显式declare的数值迁移，
则把迁移施加到状态指定维（默认第 4 维真值轴，与三态衔接 stamp 同约定）。
本件只做已declare件的机械组合，不新增任何模式、迁移或语义规则。

施加规则（机械口径，非新规则）：
  句式未命中            → 状态原样返回，mode=None，applied=False；
  命中但无迁移声明(M1/M2) → 状态原样返回，mode=命中id，applied=False；
  有迁移声明 (f,t)       → 第 dim 维 == f 时置为 t（applied=True），
                           否则定律不触发，状态原样返回（applied=False）。
fail-closed：状态/规范串/维度非法一律拒绝；文本非法按未命中处理。

自测五组：
  T1  组合封闭（模式集与迁移声明逐字等于 pattern_modes 在册口径）
  T2  三条已declare迁移各一正例（M3 2→0、M4 0→2、M5 0→1 施加到位）
  T3  未declare模式（M1/M2）命中但不动状态；定律不触发时原样返回
  T4  规范串往返（T|dddd 进出恒等口径）与三元空间规范串衔接
  T5  fail-closed（坏状态、坏维度、坏规范串全拒绝）
"""

import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
DIM = 3  # 默认真值轴（第 4 维），与三态衔接 stamp/extract 同约定


def _load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_modes = _load("pattern_modes_v0.1.py")
_ts = _load("ternary_space_v0.1.py")


def _check_dim(dim):
    if not isinstance(dim, int) or not 0 <= dim < _ts.DIM:
        raise ValueError(f"维度越界: {dim!r}（合法 0..{_ts.DIM - 1}）")
    return dim


def _as_state(state):
    """tuple/list 或规范串 → 校验后的 tuple。"""
    if isinstance(state, str):
        return _ts.from_canonical(state)
    return _ts.validate(state)


def apply(text, state, dim=DIM):
    """(文本, 状态) → (新状态 tuple, 模式 id 或 None, 是否施加)。

    只施加 pattern_modes 在册且基座显式declare的迁移；其余情形状态原样返回。
    状态/维度非法 raise ValueError（fail-closed）。
    """
    dim = _check_dim(dim)
    state = _as_state(state)
    mid = _modes.match(text)
    if mid is None:
        return state, None, False
    tr = _modes.transition(mid)
    if tr is None:  # M1/M2：基座未declare数值迁移，不代为补数
        return state, mid, False
    f, t = tr
    if state[dim] == f:
        new_state = state[:dim] + (t,) + state[dim + 1:]
        return new_state, mid, True
    return state, mid, False  # 定律不触发：现值非 from 态


# ---------------------------------------------------------------------------
# 自测（T1–T5），python pattern_transition_v0.1.py 直接运行。
# ---------------------------------------------------------------------------

def _run_selftest():
    failures = []

    # T1 组合封闭：模式集与迁移声明逐字等于 pattern_modules 在册口径
    expect_tr = {"M1": None, "M2": None, "M3": (2, 0), "M4": (0, 2), "M5": (0, 1)}
    ok = sorted(_modes.MODES) == ["M1", "M2", "M3", "M4", "M5"] and all(
        _modes.transition(m) == tr for m, tr in expect_tr.items()
    )
    if not ok:
        failures.append("T1 组合封闭不符")

    # T2 三条已declare迁移各一正例（dim=3 真值轴）
    cases = [
        ("物壮则老", (2, 1, 2, 2), (2, 1, 2, 0), "M3"),   # 2→0
        ("渊兮似万物之宗", (2, 1, 2, 0), (2, 1, 2, 2), "M4"),  # 0→2
        ("受国之垢，是谓社稷主", (2, 1, 2, 0), (2, 1, 2, 1), "M5"),  # 0→1
    ]
    for text, before, after, mid in cases:
        got, got_mid, applied = apply(text, before)
        if (got, got_mid, applied) != (after, mid, True):
            failures.append(f"T2 {text!r}: {got}/{got_mid}/{applied} ≠ {after}/{mid}/True")

    # T3 未declare模式命中不动状态；定律不触发原样返回
    got, got_mid, applied = apply("为而不争", (2, 1, 2, 2))
    if (got, got_mid, applied) != ((2, 1, 2, 2), "M2", False):
        failures.append(f"T3 M2 未保持原样: {got}/{got_mid}/{applied}")
    got, got_mid, applied = apply("不争", (2, 1, 2, 2))
    if (got, got_mid, applied) != ((2, 1, 2, 2), "M1", False):
        failures.append(f"T3 M1 未保持原样: {got}/{got_mid}/{applied}")
    got, got_mid, applied = apply("物壮则老", (2, 1, 2, 0))  # 现值 0 ≠ from 态 2
    if (got, got_mid, applied) != ((2, 1, 2, 0), "M3", False):
        failures.append(f"T3 定律误触发: {got}/{got_mid}/{applied}")
    got, got_mid, applied = apply("上善若水", (2, 1, 2, 2))  # 句式未命中
    if (got, got_mid, applied) != ((2, 1, 2, 2), None, False):
        failures.append(f"T3 未命中未原样返回: {got}/{got_mid}/{applied}")

    # T4 规范串往返与三元空间衔接
    got, got_mid, applied = apply("物壮则老", "T|2122")
    if (_ts.canonical(got), got_mid, applied) != ("T|2120", "M3", True):
        failures.append(f"T4 规范串口径: {_ts.canonical(got)}/{got_mid}/{applied}")
    if _ts.index(got) != _ts.index(_ts.from_canonical("T|2120")):
        failures.append("T4 索引不一致")

    # T5 fail-closed：坏状态、坏维度、坏规范串全拒绝
    for bad_state in [(2, 1, 2), (2, 1, 2, 3), (2, 1, 2, "x"), None, "T|21", "X|2122"]:
        try:
            apply("物壮则老", bad_state)
            failures.append(f"T5 坏状态 {bad_state!r} 未拒绝")
        except ValueError:
            pass
    for bad_dim in [4, -1, "3", None]:
        try:
            apply("物壮则老", (2, 1, 2, 2), dim=bad_dim)
            failures.append(f"T5 坏维度 {bad_dim!r} 未拒绝")
        except ValueError:
            pass

    if failures:
        for f in failures:
            print("FAIL:", f)
        raise SystemExit(1)
    print(f"ALL_GREEN pattern_transition {VERSION}: T1-T5 passed")


if __name__ == "__main__":
    _run_selftest()
