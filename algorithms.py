import random
import heapq
import time
import threading

# ─────────────────────────────────────────
# 1. DATA PACKETIZATION
# ─────────────────────────────────────────
def packetize_message(message, packet_size=8, encrypt=True):
    packets = []
    chunks = [message[i:i+packet_size] for i in range(0, len(message), packet_size)]
    for idx, chunk in enumerate(chunks):
        encrypted = xor_encrypt(chunk) if encrypt else chunk
        packets.append({
            'id': idx,
            'data': encrypted,
            'original': chunk,
            'size': len(chunk),
            'checksum': sum(ord(c) for c in chunk) % 256,
            'encrypted': encrypt
        })
    return packets

# ─────────────────────────────────────────
# 2. SECURITY LAYER - XOR Encryption
# ─────────────────────────────────────────
XOR_KEY = 42
def xor_encrypt(text):
    return ''.join(chr(ord(c) ^ XOR_KEY) for c in text)

def xor_decrypt(text):
    return xor_encrypt(text)  # XOR is symmetric

# ─────────────────────────────────────────
# 3. DIJKSTRA - Shortest Path
# ─────────────────────────────────────────
def dijkstra(graph, start, end, trusted_nodes=None):
    dist = {node: float('inf') for node in graph}
    dist[start] = 0
    prev = {node: None for node in graph}
    pq = [(0, start)]
    visited = set()
    steps = []

    while pq:
        cost, u = heapq.heappop(pq)
        if u in visited:
            continue
        visited.add(u)
        steps.append({'node': u, 'cost': cost, 'visited': list(visited)})

        if u == end:
            break

        for v, weight in graph.get(u, {}).items():
            # Skip untrusted nodes
            if trusted_nodes and v not in trusted_nodes and v != end:
                continue
            new_cost = cost + weight
            if new_cost < dist[v]:
                dist[v] = new_cost
                prev[v] = u
                heapq.heappush(pq, (new_cost, v))

    # Reconstruct path
    path = []
    node = end
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()

    if path[0] != start:
        return [], float('inf'), steps  # No path found
    return path, dist[end], steps

# ─────────────────────────────────────────
# 4. KRUSKAL - Minimum Spanning Tree
# ─────────────────────────────────────────
def find(parent, i):
    if parent[i] != i:
        parent[i] = find(parent, parent[i])
    return parent[i]

def union(parent, rank, x, y):
    rx, ry = find(parent, x), find(parent, y)
    if rank[rx] < rank[ry]: parent[rx] = ry
    elif rank[rx] > rank[ry]: parent[ry] = rx
    else: parent[ry] = rx; rank[rx] += 1

def kruskal(nodes, edges):
    edges_sorted = sorted(edges, key=lambda x: x[2])
    parent = {n: n for n in nodes}
    rank = {n: 0 for n in nodes}
    mst = []
    total_cost = 0
    steps = []

    for u, v, w in edges_sorted:
        pu, pv = find(parent, u), find(parent, v)
        if pu != pv:
            union(parent, rank, u, v)
            mst.append((u, v, w))
            total_cost += w
            steps.append({'edge': (u, v, w), 'mst_so_far': list(mst), 'cost': total_cost})

    return mst, total_cost, steps

# ─────────────────────────────────────────
# 5. QUICK SORT - Packet Sorting
# ─────────────────────────────────────────
def quick_sort(packets, steps=None, key='id'):
    if steps is None:
        steps = []
    if len(packets) <= 1:
        return packets
    pivot = packets[len(packets) // 2]
    left = [p for p in packets if p[key] < pivot[key]]
    middle = [p for p in packets if p[key] == pivot[key]]
    right = [p for p in packets if p[key] > pivot[key]]
    steps.append({
        'pivot': pivot[key],
        'left': [p[key] for p in left],
        'middle': [p[key] for p in middle],
        'right': [p[key] for p in right]
    })
    return quick_sort(left, steps, key) + middle + quick_sort(right, steps, key)

# ─────────────────────────────────────────
# 6. MERGE SORT - Parallel Merge Sort
# ─────────────────────────────────────────
def merge_sort(packets, steps=None, key='id'):
    if steps is None:
        steps = []
    if len(packets) <= 1:
        return packets
    mid = len(packets) // 2
    left = merge_sort(packets[:mid], steps, key)
    right = merge_sort(packets[mid:], steps, key)
    merged = merge(left, right, key)
    steps.append({
        'left': [p[key] for p in left],
        'right': [p[key] for p in right],
        'merged': [p[key] for p in merged]
    })
    return merged

def merge(left, right, key='id'):
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i][key] <= right[j][key]:
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    return result + left[i:] + right[j:]

def parallel_merge_sort(packets, key='id'):
    """Simulate parallel merge sort using threading"""
    steps = []
    results = [None, None]

    if len(packets) <= 1:
        return packets, steps

    mid = len(packets) // 2

    def sort_left():
        results[0] = merge_sort(packets[:mid], steps, key)

    def sort_right():
        results[1] = merge_sort(packets[mid:], steps, key)

    t1 = threading.Thread(target=sort_left)
    t2 = threading.Thread(target=sort_right)
    t1.start(); t2.start()
    t1.join(); t2.join()

    merged = merge(results[0], results[1], key)
    steps.append({'type': 'parallel_merge', 'left': [p[key] for p in results[0]],
                  'right': [p[key] for p in results[1]], 'merged': [p[key] for p in merged]})
    return merged, steps

# ─────────────────────────────────────────
# 7. KNAPSACK - Bandwidth Optimization
# ─────────────────────────────────────────
def knapsack(packets, bandwidth_limit):
    """
    packets: list of {id, size, priority}
    bandwidth_limit: max bandwidth
    Returns: best packet selection to maximize priority within bandwidth
    """
    n = len(packets)
    W = bandwidth_limit
    dp = [[0] * (W + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        p = packets[i-1]
        weight = p['size']
        value = p.get('priority', 1)
        for w in range(W + 1):
            dp[i][w] = dp[i-1][w]
            if weight <= w:
                dp[i][w] = max(dp[i][w], dp[i-1][w - weight] + value)

    # Backtrack
    selected = []
    w = W
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i-1][w]:
            selected.append(packets[i-1])
            w -= packets[i-1]['size']

    return selected, dp[n][W]

# ─────────────────────────────────────────
# 8. PACKET LOSS SIMULATION
# ─────────────────────────────────────────
def simulate_transmission(packets, loss_rate=0.2):
    transmitted = []
    lost = []
    for p in packets:
        if random.random() < loss_rate:
            lost.append(p['id'])
        else:
            transmitted.append(p)
    return transmitted, lost

def retransmit(all_packets, lost_ids):
    retransmitted = [p for p in all_packets if p['id'] in lost_ids]
    return retransmitted

# ─────────────────────────────────────────
# 9. REASSEMBLY
# ─────────────────────────────────────────
def reassemble(packets):
    sorted_packets = sorted(packets, key=lambda p: p['id'])
    message = ''
    for p in sorted_packets:
        data = p['data']
        if p.get('encrypted'):
            data = xor_decrypt(data)
        message += data 
    return message

# ─────────────────────────────────────────
# 10. DEFAULT NETWORK TOPOLOGY
# ─────────────────────────────────────────
def get_default_network():
    nodes = ['PC-A', 'PC-B', 'PC-C', 'Router-1', 'Router-2', 'Switch-1', 'Switch-2', 'Server']
    graph = {
        'PC-A':     {'Switch-1': 2, 'Router-1': 5},
        'PC-B':     {'Switch-1': 1},
        'PC-C':     {'Switch-2': 3},
        'Switch-1': {'PC-A': 2, 'PC-B': 1, 'Router-1': 2},
        'Switch-2': {'PC-C': 3, 'Router-2': 2},
        'Router-1': {'Switch-1': 2, 'Router-2': 4, 'Server': 6, 'PC-A': 5},
        'Router-2': {'Switch-2': 2, 'Router-1': 4, 'Server': 3},
        'Server':   {'Router-1': 6, 'Router-2': 3},
    }
    edges = [
        ('PC-A','Switch-1',2), ('PC-B','Switch-1',1), ('PC-C','Switch-2',3),
        ('Switch-1','Router-1',2), ('Switch-2','Router-2',2),
        ('Router-1','Router-2',4), ('Router-1','Server',6), ('Router-2','Server',3),
    ]
    trusted = ['PC-A','PC-B','PC-C','Switch-1','Switch-2','Router-1','Router-2','Server']
    return nodes, graph, edges, trusted
