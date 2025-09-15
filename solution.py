rates = [
    "GBP:EUR:1.16",   # 1 GBP -> 1.16 EUR
    "USD:CAD:1.36",   
    "USD:EUR:0.92",
    "EUR:USD:1.09",
    "EUR:CAD:1.47",
    "GBP:USD:1.27",
    "EUR:CHF:0.98",
    "CHF:JPY:168.0",
    "JPY:AUD:0.011",
    "AUD:USD:0.67",
    "USD:MXN:18.2",
    "MXN:BRL:0.29",
    "BRL:EUR:0.18",
    "EUR:INR:89.0",
    "USD:INR:82.0",
    "CNY:USD:0.14",
    "USD:CNY:7.10"
]

# level 1 solution

def parse_rates(rates):
    parsed = []
    for s in rates:
        a, b, r = s.split(":")
        parsed.append((a, b, float(r)))
    return parsed

def convert_l1(amount, src, dst, rates):
    """
    Direct-edge only, linear scan. Assumes valid inputs.
    """
    for a, b, r in parse_rates(rates):
        if a == src and b == dst:
            return amount * r
    # per Level 1 rubric: no reverse/indirect handling
    raise ValueError("No direct rate available.")

# level 2 solution

from collections import defaultdict

def build_rate_map_bidirectional(rates):
    """
    Build a hash map for O(1) lookups and add reverse edges with reciprocal rates.
    """
    m = defaultdict(dict)
    for s in rates:
        a, b, r = s.split(":")
        r = float(r)
        m[a][b] = r
        # add reverse automatically
        if r == 0:
            continue
        m[b][a] = 1.0 / r
    return m

def convert_l2(amount, src, dst, rates):
    """
    Direct only (one hop), but allows reverse via reciprocals.
    Includes basic error handling for unknown currencies/edges.
    """
    m = build_rate_map_bidirectional(rates)
    if src not in m:
        raise ValueError(f"Unknown source currency: {src}")
    if dst not in m:
        raise ValueError(f"Unknown destination currency: {dst}")
    if dst not in m[src]:
        raise ValueError(f"No direct conversion between {src} and {dst}.")
    return amount * m[src][dst]

# level 3 solution

from collections import defaultdict

def build_graph_bidirectional(rates):
    g = defaultdict(dict)
    for s in rates:
        a, b, r = s.split(":")
        r = float(r)
        g[a][b] = r
        if r != 0:
            g[b][a] = 1.0 / r
    return g

def convert_l3(amount, src, dst, rates):
    """
    Try direct first; if not present, try exactly one intermediate (two hops total).
    Maintain visited to avoid trivial cycles (although depth=2 makes this unlikely).
    """
    g = build_graph_bidirectional(rates)
    if src not in g or dst not in g:
        raise ValueError("Unknown currency.")

    # Direct
    if dst in g[src]:
        return amount * g[src][dst]

    # One-intermediate hop: src -> mid -> dst
    visited = {src}
    for mid, r1 in g[src].items():
        if mid in visited: 
            continue
        visited.add(mid)
        r2 = g[mid].get(dst)
        if r2 is not None:
            return amount * r1 * r2

    raise ValueError(f"No single-intermediate path from {src} to {dst}.")

# level 4 solution

from collections import deque, defaultdict

def build_graph(rates, bidirectional=True):
    """
    Build an adjacency map. If bidirectional=True, add implicit reciprocal edges
    only when a reverse edge is not explicitly provided.
    """
    g = defaultdict(dict)  # g[u][v] = rate u->v
    for s in rates:
        a, b, r = s.split(":")
        a = a.upper(); b = b.upper()
        r = float(r)
        g[a][b] = r
    if bidirectional:
        for a in list(g.keys()):
            for b, r in list(g[a].items()):
                if r != 0 and a not in g[b]:
                    g[b][a] = 1.0 / r
    return g

def convert_l4(amount, src, dst, rates, bidirectional=True):
    """
    BFS over the currency graph. If bidirectional=True, reverse edges are
    synthesized via reciprocals to satisfy reverse-path tests.
    Returns the converted amount.
    """
    src = src.upper(); dst = dst.upper()
    if src == dst:
        return amount

    g = build_graph(rates, bidirectional=bidirectional)

    # Collect all known nodes (keys plus neighbors)
    nodes = set(g.keys())
    for u in g:
        nodes.update(g[u].keys())

    if src not in nodes:
        raise ValueError(f"Unknown source currency: {src}")
    if dst not in nodes:
        raise ValueError(f"Unknown destination currency: {dst}")

    # Standard BFS
    seen = {src}
    q = deque([(src, 1.0)])      # (currency, cumulative_rate)

    while q:
        cur, cur_rate = q.popleft()
        for nxt, edge_rate in g.get(cur, {}).items():
            if nxt in seen:
                continue
            new_rate = cur_rate * edge_rate
            if nxt == dst:
                return amount * new_rate
            seen.add(nxt)
            q.append((nxt, new_rate))

    raise ValueError(f"{dst} is not reachable from {src} with given rates.")

# test cases

# Add a tiny disconnected island so we can test "known but unreachable"
rates_with_island = rates + [
    "SEK:NOK:1.00",
    "NOK:SEK:1.01",
]

functions = [convert_l1, convert_l2, convert_l3, convert_l4]

cases = [
    # 1) Direct path (baseline)
    (2.0, "USD", "CAD", rates),

    # 2) Reverse path (requires reciprocal handling)
    (2.0, "CAD", "USD", rates),

    # 3) Single-intermediate path (also provides branching)
    #    GBP->CAD via either GBP->EUR->CAD or GBP->USD->CAD
    (2.0, "GBP", "CAD", rates),

    # 4) Multi-hop (3+ edges) — requires BFS / Level 4
    (2.0, "GBP", "INR", rates),
    (2.0, "CHF", "USD", rates),

    # 5) Cycle presence / identity
    #    Convert to same currency (should return amount)
    (2.0, "EUR", "EUR", rates),

    # 6) Disconnected but known currencies (unreachable)
    #    SEK and NOK exist, but are isolated from GBP
    (2.0, "GBP", "SEK", rates_with_island),

    # 7) Unknown currency codes
    (2.0, "GBP", "XXX", rates),

    # 8) Invalid / malformed inputs
    (2.0, "usd", "CAD", rates),       # case mismatch
    (2.0, "USD", "CADDDD", rates),    # bogus code
    (2.0, "JPY", "CAD", rates),  # L3 should fail, L4 should pass
    (2.0, "GBP", "JPY", rates)  # L3 should fail, L4 should pass
]

for func in functions:
    for amount, src, dst, r in cases:
        try:
            result = func(amount, src, dst, r)
            print(f"{func.__name__} {src}->{dst}: {result}")
        except Exception as e:
            print(f"{func.__name__} {src}->{dst} failed: {e}")