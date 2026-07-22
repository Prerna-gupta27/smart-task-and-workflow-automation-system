"""
Data Structure: Directed Graph (Adjacency List)

Used to represent project and task dependencies.

Example dependency chain:
  Database Setup → API Development → Testing → Deployment

Supports:
  - Adding dependency edges
  - Topological sort (execution order)
  - Cycle detection (prevent circular dependencies)
  - Finding all dependents / prerequisites of a node
"""
from collections import defaultdict, deque
from typing import Any


class DependencyGraph:
    """
    Directed Acyclic Graph (DAG) for project/task dependencies.

    Nodes are task_id or project_id strings.
    Edge A → B means "B depends on A" (A must complete before B).

    Time Complexity:
      add_node:           O(1)
      add_dependency:     O(1)
      topological_sort:   O(V + E)
      has_cycle:          O(V + E)
      get_prerequisites:  O(V + E)
    """

    def __init__(self) -> None:
        # adjacency list: node → set of nodes that depend on it
        self._graph: dict[str, set[str]] = defaultdict(set)
        # reverse adjacency: node → set of nodes it depends on
        self._reverse: dict[str, set[str]] = defaultdict(set)
        # node metadata
        self._node_data: dict[str, Any] = {}

    def add_node(self, node_id: str, data: Any = None) -> None:
        """Register a node (task or project) in the graph."""
        if node_id not in self._graph:
            self._graph[node_id] = set()
            self._reverse[node_id] = set()
        self._node_data[node_id] = data

    def add_dependency(self, prerequisite_id: str, dependent_id: str) -> None:
        """
        Add an edge: prerequisite_id → dependent_id.
        'dependent_id' cannot start until 'prerequisite_id' is done.
        
        Raises ValueError if adding this edge creates a cycle.
        """
        self.add_node(prerequisite_id)
        self.add_node(dependent_id)

        self._graph[prerequisite_id].add(dependent_id)
        self._reverse[dependent_id].add(prerequisite_id)

        if self.has_cycle():
            # Roll back the edge
            self._graph[prerequisite_id].discard(dependent_id)
            self._reverse[dependent_id].discard(prerequisite_id)
            raise ValueError(
                f"Adding dependency '{prerequisite_id}' → '{dependent_id}' "
                f"would create a circular dependency."
            )

    def remove_dependency(self, prerequisite_id: str, dependent_id: str) -> None:
        """Remove an existing edge."""
        self._graph[prerequisite_id].discard(dependent_id)
        self._reverse[dependent_id].discard(prerequisite_id)

    def get_dependents(self, node_id: str) -> list[str]:
        """Return all nodes that directly depend on node_id."""
        return list(self._graph.get(node_id, set()))

    def get_prerequisites(self, node_id: str) -> list[str]:
        """Return all nodes that node_id directly depends on."""
        return list(self._reverse.get(node_id, set()))

    def get_all_prerequisites(self, node_id: str) -> set[str]:
        """Return ALL transitive prerequisites for a node (BFS)."""
        visited: set[str] = set()
        queue: deque[str] = deque(self._reverse.get(node_id, set()))
        while queue:
            current = queue.popleft()
            if current not in visited:
                visited.add(current)
                queue.extend(self._reverse.get(current, set()))
        return visited

    def topological_sort(self) -> list[str]:
        """
        Return nodes in topological order (Kahn's algorithm / BFS).
        Nodes with no prerequisites come first.
        
        Raises ValueError if a cycle is detected.
        """
        in_degree: dict[str, int] = {node: len(deps) for node, deps in self._reverse.items()}
        queue: deque[str] = deque(
            node for node, deg in in_degree.items() if deg == 0
        )
        result: list[str] = []

        while queue:
            node = queue.popleft()
            result.append(node)
            for dependent in self._graph.get(node, set()):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(result) != len(self._graph):
            raise ValueError("Cycle detected — topological sort is not possible.")
        return result

    def has_cycle(self) -> bool:
        """Return True if the graph contains a directed cycle (DFS-based)."""
        visited: set[str] = set()
        rec_stack: set[str] = set()

        def dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            for neighbor in self._graph.get(node, set()):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            rec_stack.discard(node)
            return False

        for node in list(self._graph.keys()):
            if node not in visited:
                if dfs(node):
                    return True
        return False

    def nodes(self) -> list[str]:
        """Return all node IDs."""
        return list(self._graph.keys())

    def node_data(self, node_id: str) -> Any:
        """Return metadata stored for a node."""
        return self._node_data.get(node_id)

    def to_dict(self) -> dict[str, list[str]]:
        """Serialize the graph as {node: [dependents]} for JSON output."""
        return {node: list(deps) for node, deps in self._graph.items()}

    def __repr__(self) -> str:
        return f"DependencyGraph(nodes={len(self._graph)}, edges={sum(len(d) for d in self._graph.values())})"


# ─── Module-level singleton (per-project graphs stored in a HashMap) ───────────
_project_graphs: dict[str, DependencyGraph] = {}


def get_project_graph(project_id: str) -> DependencyGraph:
    """Return (or create) the dependency graph for a given project."""
    if project_id not in _project_graphs:
        _project_graphs[project_id] = DependencyGraph()
    return _project_graphs[project_id]
