from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import random
from .algorithms import (
    packetize_message, dijkstra, kruskal, quick_sort, merge_sort,
    parallel_merge_sort, knapsack, simulate_transmission, retransmit,
    reassemble, get_default_network, xor_encrypt, xor_decrypt
)

def dashboard(request):
    nodes, graph, edges, trusted = get_default_network()
    return render(request, 'simulator/dashboard.html', {
        'nodes': json.dumps(nodes),
        'graph': json.dumps(graph),
        'edges': json.dumps(edges),
    })

@csrf_exempt
def simulate_full(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST only'}, status=405)
    
    data = json.loads(request.body)
    message = data.get('message', 'Hello Network!')
    source = data.get('source', 'PC-A')
    dest = data.get('destination', 'Server')
    packet_size = int(data.get('packet_size', 8))
    loss_rate = float(data.get('loss_rate', 0.2))
    bandwidth = int(data.get('bandwidth', 30))
    sort_algo = data.get('sort_algo', 'quick')
    encrypt = data.get('encrypt', True)
    custom_nodes = data.get('custom_nodes', None)
    custom_edges = data.get('custom_edges', None)

    nodes, graph, edges, trusted = get_default_network()
    
    # Use custom topology if provided
    if custom_nodes and custom_edges:
        nodes = custom_nodes
        graph = {}
        for e in custom_edges:
            u, v, w = e['from'], e['to'], e['weight']
            graph.setdefault(u, {})[v] = w
            graph.setdefault(v, {})[u] = w
        edges = [(e['from'], e['to'], e['weight']) for e in custom_edges]
        trusted = nodes

    result = {}

    # Step 1: Packetize
    packets = packetize_message(message, packet_size, encrypt)
    result['packets'] = packets
    result['total_packets'] = len(packets)

    # Step 2: Dijkstra routing
    path, cost, dijkstra_steps = dijkstra(graph, source, dest, trusted)
    result['path'] = path
    result['path_cost'] = cost if cost != float('inf') else -1
    result['dijkstra_steps'] = dijkstra_steps[:10]

    # Step 3: Kruskal MST
    mst, mst_cost, kruskal_steps = kruskal(nodes, edges)
    result['mst'] = [{'u': e[0], 'v': e[1], 'w': e[2]} for e in mst]
    result['mst_cost'] = mst_cost
    result['kruskal_steps'] = [{'edge': list(s['edge']), 'cost': s['cost']} for s in kruskal_steps]

    # Step 4: Shuffle & Sort
    shuffled = packets.copy()
    random.shuffle(shuffled)
    sort_steps = []
    if sort_algo == 'quick':
        sorted_packets = quick_sort([dict(p) for p in shuffled], sort_steps)
        result['sort_algo_used'] = 'Quick Sort'
    elif sort_algo == 'merge':
        sorted_packets = merge_sort([dict(p) for p in shuffled], sort_steps)
        result['sort_algo_used'] = 'Merge Sort'
    else:
        sorted_packets, sort_steps = parallel_merge_sort([dict(p) for p in shuffled])
        result['sort_algo_used'] = 'Parallel Merge Sort'
    
    result['shuffled_order'] = [p['id'] for p in shuffled]
    result['sorted_order'] = [p['id'] for p in sorted_packets]
    result['sort_steps'] = sort_steps[:8]

    # Step 5: Knapsack bandwidth optimization
    packets_with_priority = []
    for p in packets:
        packets_with_priority.append({**p, 'priority': p['size'] + random.randint(1,5)})
    selected, knap_value = knapsack(packets_with_priority, bandwidth)
    result['knapsack_selected'] = [p['id'] for p in selected]
    result['knapsack_value'] = knap_value
    result['bandwidth_used'] = sum(p['size'] for p in selected)

    # Step 6: Packet loss simulation
    transmitted, lost_ids = simulate_transmission(sorted_packets, loss_rate)
    result['transmitted_count'] = len(transmitted)
    result['lost_ids'] = lost_ids
    result['loss_rate_pct'] = round(len(lost_ids)/len(packets)*100, 1) if packets else 0

    # Step 7: Retransmit lost
    retransmitted = retransmit(packets, lost_ids)
    final_packets = transmitted + retransmitted
    result['retransmitted_count'] = len(retransmitted)

    # Step 8: Reassemble
    try:
        recovered = reassemble(final_packets)
        result['recovered_message'] = recovered
        result['success'] = recovered == message
    except:
        result['recovered_message'] = '(Error in reassembly)'
        result['success'] = False

    # Security check: detect unauthorized
    unauthorized = [n for n in graph.keys() if n not in trusted]
    result['unauthorized_nodes'] = unauthorized
    result['security_alert'] = len(unauthorized) > 0

    return JsonResponse(result)

@csrf_exempt  
def get_network(request):
    nodes, graph, edges, trusted = get_default_network()
    return JsonResponse({
        'nodes': nodes,
        'graph': graph,
        'edges': [{'from': e[0], 'to': e[1], 'weight': e[2]} for e in edges],
        'trusted': trusted
    })
