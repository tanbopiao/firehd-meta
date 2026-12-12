# -*- coding: utf-8 -*-
"""Ternary Value Space v0.1 — 四维三值空间形式化（81 首空间的可计算底座）

定位：三值真值范式形式化的第一件公开算子。定位原语的真值轴是「四维三值
状态（81 首空间）」，本算子把这个空间本身操作化：枚举、规范串、双射索引、
汉明邻接，全部纯标准库、可机验，为后续「坐标 → 基符链」分解类算子提供
公开的基座索引空间。

空间定义：4 维，每维取值 {0, 1, 2}，规模 3⁴ = 81，有限封闭、可枚举。
  规范串：T|<d0><d1><d2><d3>（如 T|0120）；
  索引：字典序双射，index(v) = Σ dᵢ·3^(3-i)，值域 0..80，一一对应；
  邻接：汉明距离 1 的两个状态互为邻居，每状态恰 8 个邻居。

纪律：任一维越界即拒绝（fail-closed），零临场造维；换表不换值——
本算子不依赖任何具体编码表，仅提供空间结构本身。

自测五组：
  T1  枚举封闭（81 状态、无重复、字典序）
  T2  双射与规范串往返（81/81 恒等）
  T3  邻接对称（每状态 8 邻居、距离对称、邻居集一致）
  T4  与符号编码表对齐（28 宿三值全部落入空间且互异）
  T5  fail-closed（越界维、错长、伪造规范串全拒绝）
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"
DIM = 4
RADIX = 3
SIZE = RADIX ** DIM  # 81
TABLE_FILE = "symbol_table_28_mansions_v0.2.json"


def validate(value):
    """四维三值校验。合法返回 tuple，非法 raise ValueError（fail-closed）。"""
    if not isinstance(value, (tuple, list)) or len(value) != DIM:
        raise ValueError(f"维度越界: {value!r}（须为 {DIM} 维）")
    for d in value:
        if d not in (0, 1, 2):
            raise ValueError(f"维值越界: {value!r}（每维须 ∈ {{0,1,2}}）")
    return tuple(value)


def enumerate_all():
    """81 首全枚举，字典序（d0 主序）。每次返回新列表，调用方可自由使用。"""
    out = []
    for d0 in range(3):
        for d1 in range(3):
            for d2 in range(3):
                for d3 in range(3):
                    out.append((d0, d1, d2, d3))
    return out


def canonical(value):
    """状态 → 规范串 T|dddd。"""
    validate(value)
    return "T|" + "".join(str(d) for d in value)


def from_canonical(code):
    """规范串 → 状态（校验后重建）。"""
    if not isinstance(code, str) or not code.startswith("T|"):
        raise ValueError(f"规范串非法: {code!r}（须形如 T|0120）")
    body = code[2:]
    if len(body) != DIM or any(c not in "012" for c in body):
        raise ValueError(f"规范串非法: {code!r}（{DIM} 位、每位 ∈ {{0,1,2}}）")
    return tuple(int(c) for c in body)


def index(value):
    """状态 → 双射索引（字典序，0..80）。"""
    validate(value)
    idx = 0
    for d in value:
        idx = idx * RADIX + d
    return idx


def from_index(i):
    """索引 → 状态。越界拒绝。"""
    if not isinstance(i, int) or not 0 <= i < SIZE:
        raise ValueError(f"索引越界: {i!r}（合法 0..{SIZE - 1}）")
    out = []
    for _ in range(DIM):
        out.append(i % RADIX)
        i //= RADIX
    return tuple(reversed(out))


def hamming(a, b):
    """两状态汉明距离（0..4）。"""
    validate(a)
    validate(b)
    return sum(1 for x, y in zip(a, b) if x != y)


def neighbors(value):
    """汉明距离 1 的全部邻居（恰 8 个），字典序。"""
    validate(value)
    out = []
    for pos in range(DIM):
        for d in (0, 1, 2):
            if d != value[pos]:
                out.append(value[:pos] + (d,) + value[pos + 1:])
    return out


def load_mansion_trits():
    """读符号编码表 28 宿三值（换表不换值：仅读取，不改表）。"""
    with open(os.path.join(HERE, TABLE_FILE), encoding="utf-8") as f:
        table = json.load(f)
    return {m["id"]: tuple(m["trits"]) for m in table["mansions"]}


# ---------------- 自测 ----------------

def _self_test():
    results = []

    # T1 枚举封闭
    all_states = enumerate_all()
    ok = len(all_states) == SIZE and len(set(all_states)) == SIZE \
        and all_states == sorted(all_states)
    results.append(("T1 枚举封闭（81 状态、无重复、字典序）", ok))

    # T2 双射与规范串往返
    ok = all(from_index(index(v)) == v for v in all_states)
    ok = ok and [index(v) for v in all_states] == list(range(SIZE))
    ok = ok and all(from_canonical(canonical(v)) == v for v in all_states)
    results.append(("T2 双射与规范串往返（81/81 恒等）", ok))

    # T3 邻接对称（81² 逐对核验，机验代价可忽略）
    ok = True
    for v in all_states:
        ns = neighbors(v)
        if len(ns) != 8 or len(set(ns)) != 8 or any(hamming(v, n) != 1 for n in ns):
            ok = False
            break
        for n in ns:
            if v not in neighbors(n):
                ok = False
                break
    results.append(("T3 邻接对称（8 邻居、逐对互称）", ok))

    # T4 与符号编码表对齐
    trits = load_mansion_trits()
    vals = list(trits.values())
    ok = len(vals) == 28 and len(set(vals)) == 28
    try:
        for v in vals:
            validate(v)
    except ValueError:
        ok = False
    results.append(("T4 与符号编码表对齐（28 宿三值全部在册且互异）", ok))

    # T5 fail-closed
    ok = True
    bad_values = [(0, 0, 0), (0, 0, 0, 3), (0, 0, 0, -1), (0, 0, 0, "1"),
                  (0, 0, 0, 0, 0), None, "0120"]
    for bad in bad_values:
        try:
            validate(bad)
            ok = False
        except ValueError:
            pass
    bad_codes = ["X|0120", "T|012", "T|01200", "T|0123", "T|", "T|000a", 42]
    for bad in bad_codes:
        try:
            from_canonical(bad)
            ok = False
        except ValueError:
            pass
    for bad in [-1, SIZE, "0"]:
        try:
            from_index(bad)
            ok = False
        except ValueError:
            pass
    results.append(("T5 fail-closed（越界维/错长/伪造串/越界索引全拒绝）", ok))

    return results


if __name__ == "__main__":
    all_green = True
    for name, ok in _self_test():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        all_green = all_green and ok
    print("ALL_GREEN" if all_green else "HAS_FAILURE")
    raise SystemExit(0 if all_green else 1)
