from statistics import mean
import networkx as nx


def small_world_reference(graph, seed=20261110, samples=10):
    if len(graph) < 4:
        return {"status": "insufficient_nodes"}

    observed_c = nx.average_clustering(graph)
    observed_l = nx.average_shortest_path_length(graph)

    references = []
    original_edges = {frozenset(e) for e in graph.edges}
    attempts = 10 * graph.number_of_edges()

    for i in range(samples):
        random_graph = graph.copy()

        swaps = nx.connected_double_edge_swap(
            random_graph,
            nswap=attempts,
            seed=seed + i,
        )

        assert nx.is_connected(random_graph)
        assert dict(random_graph.degree()) == dict(graph.degree())

        references.append({
            "seed": seed + i,
            "successful_swaps": swaps,
            "changed_edges": len(
                {frozenset(e) for e in random_graph.edges}
                - original_edges
            ),
            "clustering": nx.average_clustering(random_graph),
            "average_path_length":
                nx.average_shortest_path_length(random_graph),
        })

    random_c = mean(r["clustering"] for r in references)
    random_l = mean(r["average_path_length"] for r in references)

    gamma = observed_c / random_c if random_c > 0 else None
    lambda_ratio = observed_l / random_l if random_l > 0 else None

    sigma = (
        gamma / lambda_ratio
        if gamma is not None and lambda_ratio
        else None
    )

    return {
        "method": "connected_degree_preserving_edge_swap",
        "scope": "largest_connected_component",
        "reference_samples": samples,
        "swap_attempts_per_sample": attempts,
        "observed_clustering": observed_c,
        "observed_average_path_length": observed_l,
        "random_mean_clustering": random_c,
        "random_mean_path_length": random_l,
        "gamma": gamma,
        "lambda": lambda_ratio,
        "sigma": sigma,
        "reference_results": references,
        "status": (
            "comparison_available"
            if sigma is not None
            and all(r["changed_edges"] > 0 for r in references)
            else "inconclusive_reference"
        ),
    }


def structural_metrics(graph, communities, seed=20261110):
    graph = nx.Graph(graph)
    removed_loops = nx.number_of_selfloops(graph)
    graph.remove_edges_from(nx.selfloop_edges(graph))

    if not graph:
        raise ValueError("Empty graph")

    components = sorted(
        nx.connected_components(graph),
        key=lambda c: (-len(c), sorted(c)),
    )

    largest = graph.subgraph(components[0]).copy()

    distance_sum = 0.0
    reachable_pairs = 0

    for component in components:
        n = len(component)

        if n < 2:
            continue

        subgraph = graph.subgraph(component)
        pairs = n * (n - 1) // 2

        distance_sum += (
            nx.average_shortest_path_length(subgraph) * pairs
        )
        reachable_pairs += pairs

    total_pairs = len(graph) * (len(graph) - 1) // 2
    core_numbers = nx.core_number(graph)
    max_core = max(core_numbers.values())

    community_results = []
    node_metrics = {}

    for index, community in enumerate(communities):
        subgraph = graph.subgraph(community)
        local_core = nx.core_number(subgraph)
        max_local_core = max(local_core.values())

        central_nodes = sorted(
            subgraph,
            key=lambda n: (-subgraph.degree(n), n),
        )[:3]

        core_nodes = sorted(
            n for n in subgraph
            if local_core[n] == max_local_core
            and max_local_core > 0
        )

        community_results.append({
            "community": index,
            "size": len(community),
            "internal_edges": subgraph.number_of_edges(),
            "max_local_core": max_local_core,
            "core_nodes": core_nodes,
            "central_nodes": central_nodes,
        })

        for node in community:
            node_metrics[node] = {
                "community": index,
                "degree": graph.degree(node),
                "core_number": core_numbers[node],
                "local_core_number": local_core[node],
            }

    assert set(node_metrics) == set(graph)

    metrics = {
        "networkx_version": nx.__version__,
        "seed": seed,
        "removed_self_loops": removed_loops,
        "nodes": len(graph),
        "edges": graph.number_of_edges(),
        "isolates": nx.number_of_isolates(graph),
        "components": len(components),
        "largest_component_size": len(largest),
        "largest_component_coverage": len(largest) / len(graph),
        "reachable_pairs": reachable_pairs,
        "reachable_pair_fraction": (
            reachable_pairs / total_pairs if total_pairs else None
        ),
        "average_shortest_path_reachable_pairs": (
            distance_sum / reachable_pairs if reachable_pairs else None
        ),
        "average_shortest_path_lcc":
            nx.average_shortest_path_length(largest),
        "diameter_lcc": nx.diameter(largest),
        "average_clustering": nx.average_clustering(graph),
        "transitivity": nx.transitivity(graph),
        "modularity": (
            nx.community.modularity(graph, communities)
            if graph.number_of_edges() else None
        ),
        "max_core": max_core,
        "max_core_nodes": sorted(
            n for n in graph
            if core_numbers[n] == max_core and max_core > 0
        ),
        "communities": community_results,
        "small_world": small_world_reference(largest, seed),
    }

    return metrics, node_metrics
