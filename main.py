import os
import sys

# Minimum Spanning Tree Blitz solver (Kruskal + union-find).
# Input: one graph, first line "V E", then E lines "u v w" (0-based).
# Output: exact MST total weight, or -1 when disconnected.
# Reads stdin per the brief; falls back to /input/<id>.in and also
# writes /output/<id>.out in that mode (harness file layout).
#
# Optimisations:
# - Edges are packed into single ints, (w << 2b) | (u << b) | v with
#   b = bits per vertex id, so sorting is a plain C int sort instead
#   of tuple comparisons. No wmin offset pass is needed: the low 2b
#   bits are always < 2**2b, so packed keys order by w first even for
#   negative w (key lies in [w*2**2b, (w+1)*2**2b)), and the weight
#   is recovered exactly with an arithmetic right shift.
# - The pure-Python path packs in a single pass over the token list
#   (no sliced u/v/w column copies, no separate min() scan).
# - Union-find find is inlined with path halving; the scan stops as
#   soon as V-1 edges are taken, so dense graphs rarely scan the
#   whole edge list. Kruskal beats heap-Prim here because the sort
#   runs in C while Prim's per-edge heap work is Python-level, for
#   sparse and dense alike at the sizes that fit the input; equal
#   weights need no special casing.
# - Inputs over 4 MB take a numpy path when numpy is importable
#   (vectorised parse/pack/sort, then the same union-find scan over
#   a plain list), with a pure-Python fallback; below that the
#   ~0.15s numpy import costs more than it saves. When every
#   endpoint is in range (the common case) the numpy path packs
#   from strided views instead of fancy-index copies, and it does
#   not spend a temp-array pass filtering self-loops: a self-loop's
#   endpoints share a root, so the scan skips it anyway.
# - Validation: a truncated body (fewer than 3E integers) is -1
#   rather than silently solving a partial graph; out-of-range
#   endpoints are dropped (self-loops too on the pure-Python path,
#   skipped by the scan on the numpy path), and fewer than V-1
#   usable edges fast-fails to -1 before the scan.


def packed_edges_numpy(data):
    # Large-input path: C-speed parse/pack/sort via numpy when present.
    # Returns (v, edges, b) or None to fall back to pure Python (which
    # also re-checks validity, so falling back is always safe).
    try:
        import numpy as np
    except Exception:
        return None
    arr = np.fromstring(data, dtype=np.int64, sep=" ")
    if arr.size < 2:
        return None
    v, e = int(arr[0]), int(arr[1])
    if v <= 1 or e < v - 1 or arr.size < 2 + 3 * e:
        return None
    body = arr[2:2 + 3 * e]
    us, vs, ws = body[0::3], body[1::3], body[2::3]
    if ws.size == 0:
        return None
    b = v.bit_length()
    shift = b + b
    # Packed keys must stay inside int64: |w| << shift plus the low
    # 2b bits. Outside this range, fall back to Python big ints.
    limit = 1 << (62 - shift)
    if int(ws.min()) < -limit or int(ws.max()) >= limit:
        return None
    # Self-loops are kept here on purpose: kruskal() finds the same
    # root for both endpoints and skips them, so filtering them out
    # would only cost an extra temp-array pass over every edge.
    if us.min() >= 0 and vs.min() >= 0 and us.max() < v and vs.max() < v:
        keys = (ws << shift) | (us << b) | vs
    else:
        keep = (us >= 0) & (us < v) & (vs >= 0) & (vs < v)
        keys = (ws[keep] << shift) | (us[keep] << b) | vs[keep]
    keys.sort()
    return v, keys.tolist(), b


def solve(data):
    if len(data) > 4_000_000:
        packed = packed_edges_numpy(data)
        if packed is not None:
            v, edges, b = packed
            return kruskal(v, edges, b)
    nums = list(map(int, data.split()))
    if len(nums) < 2:
        return -1
    v, e = nums[0], nums[1]
    if v <= 0:
        return -1
    if v == 1:
        return 0
    if e < v - 1 or len(nums) < 2 + 3 * e:
        return -1
    b = v.bit_length()
    shift = b + b
    edges = []
    append = edges.append
    del nums[2 + 3 * e:]  # drop any trailing tokens, no body copy
    it = iter(nums)
    next(it)
    next(it)
    for u in it:
        x = next(it)
        w = next(it)
        if u != x and 0 <= u < v and 0 <= x < v:
            append((w << shift) | (u << b) | x)
    edges.sort()
    return kruskal(v, edges, b)


def kruskal(v, edges, b):
    need = v - 1
    if len(edges) < need:
        return -1
    shift = b + b
    mask = (1 << b) - 1
    parent = list(range(v))
    size = [1] * v
    total = 0
    taken = 0
    for key in edges:
        u = (key >> b) & mask
        x = key & mask
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        if u != x:
            if size[u] < size[x]:
                u, x = x, u
            parent[x] = u
            size[u] += size[x]
            total += key >> shift
            taken += 1
            if taken == need:
                return total
    return -1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    files = []
    try:
        files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    except OSError:
        files = []
    if files:
        os.makedirs(out_dir, exist_ok=True)
        for name in files:
            with open(os.path.join(in_dir, name), "rb") as fh:
                result = str(solve(fh.read())) + "\n"
            with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
                fh.write(result)
            sys.stdout.write(result)
        return
    data = sys.stdin.buffer.read()
    sys.stdout.write(str(solve(data)) + "\n")


if __name__ == "__main__":
    main()
