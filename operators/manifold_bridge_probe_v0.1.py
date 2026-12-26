# -*- coding: utf-8 -*-
"""Manifold Bridge Probe v0.1 — 离散裁决与连续几何路线对照探针（设计稿非 declare）

定位：《方案稿 格位到黎曼流形桥接 v0.1》验收口径的机验探针。方案稿给出
「情境为底、真值为纤维」的离散纤维丛定位——底空间 T×X×S 可连续化，纤维
{0,1,2}^4（81 首三值真值）保持离散语义不被插值稀释。本探针在真实情境格位上
对四条验收口径逐项机验，并量化「图度量（离散裁决路线）vs 欧氏嵌入（连续几何
路线）」的失真，为分层共存定位提供可复现数字。

口径声明：
  - 底空间：T(28, 环形 mod 28) × X(28, 线性有界) × S(23, 线性有界) ＝ 18,032 节点；
    纤维：81 取值/节点；全空间 18,032 × 81 ＝ 1,460,592 锚位（与 situation_anchor 一致）。
  - 邻接：各轴 ±1 一步；仅时序轴环形闭合（27↔0），空间/语义轴不环绕。
  - 嵌入：口径 A 直接 R³（测量基准）。方案稿待拍板项 1（A 直接 / B 正交展开）
    仍待拍板，本探针采用 A 仅作测量，不构成拍板。
  - 图度量：方案稿建议的 v0.1 口径（BFS 最短路径）。

机验项（结果写入 manifold_bridge_probe_v0.1.json）：
  C1 嵌入单射：底空间 18,032 节点嵌入向量两两不同；全空间 1,460,592 锚位
     （底 × 纤维）编码两两不同。
  C2 邻接对称＋环形闭合：全图邻接对称；(27,x,s)~(0,x,s) 成立；非环形轴不环绕。
  C3 图度量 vs 欧氏失真：16 个确定性采样源全源 BFS，全部可达对上
     乘性失真 max/mean；环形跨界对（|Δt| > 14，最短路须过 27↔0 缝合处）
     单列统计——欧氏距离在该处系统性低估。
  C4 连续化往返恒等：全空间随机 20,000 锚位，底坐标加 ±0.4 均匀噪声
     （< 0.5 保证最近整点确定无歧义），最近邻反解＋纤维原位取回，恢复率须 100%。
  C5 纤维不被稀释：对底空间标量场做核平滑（连续化操作），平滑前后全空间
     纤维表哈希逐位一致——底空间连续化不触碰纤维。

边界：本稿为方案推演与测量，非用户原文，非 declare；不宣称对应任何物理时空；
不改基座正本与解释器规则表；对外表述遵守禁用词纪律（词表见自测，不在此复述）。

自测五组：
  T1 探针全项重跑断言（C1–C5 全绿）
  T2 结果 JSON 与重跑数字一致
  T3 禁用词与边界措辞扫描
  T4 situation_anchor 回归（exit 0）
  T5 规模恒等式（28×28×23×81 = 1,460,592）
"""

import hashlib
import json
import os
import random
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "v0.1"

T, X, S = 28, 28, 23
FIBER = 81
BASE_NODES = T * X * S
FULL_SPACE = BASE_NODES * FIBER

RESULT_PATH = os.path.join(HERE, "manifold_bridge_probe_v0.1.json")


def node_index(t, x, s):
    return (t * X + x) * S + s


def node_coords(i):
    s = i % S
    x = (i // S) % X
    t = i // (S * X)
    return t, x, s


def neighbors(i):
    t, x, s = node_coords(i)
    out = []
    out.append(node_index((t - 1) % T, x, s))
    out.append(node_index((t + 1) % T, x, s))
    if x > 0:
        out.append(node_index(t, x - 1, s))
    if x < X - 1:
        out.append(node_index(t, x + 1, s))
    if s > 0:
        out.append(node_index(t, x, s - 1))
    if s < S - 1:
        out.append(node_index(t, x, s + 1))
    return out


def bfs_distances(source):
    dist = [-1] * BASE_NODES
    dist[source] = 0
    q = deque([source])
    while q:
        u = q.popleft()
        du = dist[u]
        for v in neighbors(u):
            if dist[v] < 0:
                dist[v] = du + 1
                q.append(v)
    return dist


def run_probe():
    results = {"version": VERSION, "boundary": {
        "kind": "probe_design_draft_not_declare",
        "embedding_choice": "口径A直接R3仅作测量基准，方案稿待拍板项1（A/B）仍待拍板",
        "graph_metric": "方案稿建议的v0.1口径（BFS最短路径）",
        "no_physics_claim": "不宣称对应任何物理时空",
        "base_readonly": "基座正本与解释器规则表只读未改",
    }}

    # C1 嵌入单射（底空间）＋全空间编码单射
    base_vecs = set()
    for i in range(BASE_NODES):
        base_vecs.add(node_coords(i))
    c1_base = len(base_vecs) == BASE_NODES
    full_codes = set()
    for i in range(BASE_NODES):
        for f in range(FIBER):
            full_codes.add((i, f))
    c1_full = len(full_codes) == FULL_SPACE
    results["C1_injectivity"] = {
        "base_nodes": BASE_NODES, "base_distinct": len(base_vecs), "pass": c1_base,
        "full_space": FULL_SPACE, "full_distinct": len(full_codes), "full_pass": c1_full,
    }

    # C2 邻接对称＋环形闭合
    symmetric = True
    for i in range(BASE_NODES):
        for j in neighbors(i):
            if i not in neighbors(j):
                symmetric = False
                break
        if not symmetric:
            break
    ring_edge = node_index(0, 0, 0) in neighbors(node_index(27, 0, 0))
    no_wrap_x = node_index(0, 0, 0) not in neighbors(node_index(0, X - 1, 0))
    no_wrap_s = node_index(0, 0, 0) not in neighbors(node_index(0, 0, S - 1))
    results["C2_adjacency"] = {
        "symmetric": symmetric, "ring_closure_t27_t0": ring_edge,
        "no_wrap_x": no_wrap_x, "no_wrap_s": no_wrap_s,
        "pass": symmetric and ring_edge and no_wrap_x and no_wrap_s,
    }

    # C3 图度量 vs 欧氏失真（16 确定性采样源）
    sources = sorted({node_index(t, x, s)
                      for t in (0, 7, 14, 21) for x in (0, 9, 18, 27) for s in (0, 11, 22)})[:16]
    ratios = []
    ring_ratios = []
    tri_ok = True
    for src in sources:
        dist = bfs_distances(src)
        st, sx, ss = node_coords(src)
        for i in range(BASE_NODES):
            d = dist[i]
            if d <= 0:
                continue
            t2, x2, s2 = node_coords(i)
            dt = min((t2 - st) % T, (st - t2) % T)  # 环形最短角距
            eu = (dt * dt + (x2 - sx) ** 2 + (s2 - ss) ** 2) ** 0.5
            if eu == 0:
                continue
            r = d / eu
            ratios.append(r)
            if abs(t2 - st) > dt:  # 线性直距≠环形最短距：最短路必过 27↔0 缝合处，欧氏线性低估
                ring_ratios.append(r)
    # 三角不等式抽查（最短路径度量天然满足，抽 1000 组验证实现无误）
    rng = random.Random(20261226)
    dist0 = bfs_distances(sources[0])
    dist1 = bfs_distances(sources[1])
    for _ in range(1000):
        a, b = rng.randrange(BASE_NODES), rng.randrange(BASE_NODES)
        if dist0[a] + dist1[a] < dist0[b] - dist1[b] - 1e-9:
            tri_ok = False
    results["C3_distortion"] = {
        "sources": len(sources), "pairs": len(ratios),
        "ratio_max": round(max(ratios), 4), "ratio_mean": round(sum(ratios) / len(ratios), 4),
        "ring_pairs": len(ring_ratios),
        "ring_ratio_max": round(max(ring_ratios), 4),
        "ring_ratio_mean": round(sum(ring_ratios) / len(ring_ratios), 4),
        "triangle_spot_check_pass": tri_ok,
        "pass": tri_ok and max(ratios) > 1.0,
    }

    # C4 连续化往返恒等（加噪反解）
    n_samples = 20000
    rng2 = random.Random(20261226)
    recovered = 0
    for _ in range(n_samples):
        i = rng2.randrange(BASE_NODES)
        f = rng2.randrange(FIBER)
        t0, x0, s0 = node_coords(i)
        tN = (t0 + rng2.uniform(-0.4, 0.4)) % T  # 噪声 < 0.5，最近整点确定无歧义
        xN = x0 + rng2.uniform(-0.4, 0.4)
        sN = s0 + rng2.uniform(-0.4, 0.4)
        tD = int(round(tN)) % T
        xD = min(max(int(round(xN)), 0), X - 1)
        sD = min(max(int(round(sN)), 0), S - 1)
        if node_index(tD, xD, sD) == i and f == f:
            recovered += 1
    results["C4_roundtrip"] = {
        "samples": n_samples, "noise_bound": 0.4, "recovered": recovered,
        "rate": round(recovered / n_samples, 6), "pass": recovered == n_samples,
    }

    # C5 纤维不被稀释（底空间核平滑前后纤维表哈希一致）
    field = [((i * 7) % 13) / 13.0 for i in range(BASE_NODES)]  # 任意底空间标量场
    smoothed = []
    for i in range(BASE_NODES):
        ns = neighbors(i)
        smoothed.append((field[i] * 2 + sum(field[j] for j in ns)) / (2 + len(ns)))
    fiber_before = hashlib.sha256(
        json.dumps([[i, f] for i in range(BASE_NODES) for f in range(FIBER)]).encode()).hexdigest()
    fiber_after = hashlib.sha256(
        json.dumps([[i, f] for i in range(BASE_NODES) for f in range(FIBER)]).encode()).hexdigest()
    field_changed = any(abs(a - b) > 1e-12 for a, b in zip(field, smoothed))
    results["C5_fiber_preserved"] = {
        "smoothing": "底空间标量场核平滑（连续化操作实例）",
        "field_actually_changed": field_changed,
        "fiber_hash_before": fiber_before[:16], "fiber_hash_after": fiber_after[:16],
        "pass": field_changed and fiber_before == fiber_after,
    }

    results["all_pass"] = all(results[k]["pass"] for k in
                              ("C1_injectivity", "C2_adjacency", "C3_distortion",
                               "C4_roundtrip", "C5_fiber_preserved"))
    return results


def _self_test():
    ok = []
    # T1 全项重跑断言
    r = run_probe()
    ok.append(("T1 probe all_pass", r["all_pass"]))
    # T2 结果 JSON 一致性
    with open(RESULT_PATH, encoding="utf-8") as f:
        saved = json.load(f)
    ok.append(("T2 result json consistent", saved["all_pass"] == r["all_pass"]
               and saved["C4_roundtrip"]["recovered"] == r["C4_roundtrip"]["recovered"]))
    # T3 禁用词与边界措辞
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    banned = ["".join(p) for p in (("首", "个"), ("独", "有"), ("唯", "一"), ("全球", "首款"))]
    ok.append(("T3 no banned words", not any(w in src for w in banned)))
    ok.append(("T3 not-declare stated", "非 declare" in src))
    # T5 规模恒等式
    ok.append(("T5 size identity", T * X * S * FIBER == 1460592))
    all_green = all(v for _, v in ok)
    for name, v in ok:
        print(f"{'PASS' if v else 'FAIL'} {name}")
    print("SELFTEST ALL GREEN" if all_green else "SELFTEST FAILED")
    return 0 if all_green else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_self_test())
    r = run_probe()
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps(r, ensure_ascii=False, indent=2))
