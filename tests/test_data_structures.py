"""
Tests for all 5 custom data structures:
  - Queue (FIFO)
  - Stack (LIFO)
  - HashMap (Session store)
  - Priority Queue (Heap)
  - Graph (DAG)
"""
import pytest
from datetime import datetime, timedelta

from app.common.data_structures.queue import NotificationQueue
from app.common.data_structures.stack import TaskHistoryStack
from app.common.data_structures.hashmap import SessionHashMap, SessionData
from app.common.data_structures.priority_queue import TaskPriorityQueue
from app.common.data_structures.graph import DependencyGraph
from app.common.constants import TaskPriority


# ─── Queue Tests ──────────────────────────────────────────────────────────────
class TestNotificationQueue:
    def test_enqueue_dequeue_fifo(self):
        q = NotificationQueue()
        q.enqueue("first")
        q.enqueue("second")
        q.enqueue("third")
        assert q.dequeue() == "first"
        assert q.dequeue() == "second"

    def test_peek_does_not_remove(self):
        q = NotificationQueue()
        q.enqueue("item")
        assert q.peek() == "item"
        assert q.size() == 1

    def test_is_empty(self):
        q = NotificationQueue()
        assert q.is_empty()
        q.enqueue("x")
        assert not q.is_empty()

    def test_dequeue_empty_raises(self):
        q = NotificationQueue()
        with pytest.raises(IndexError):
            q.dequeue()

    def test_drain_returns_all(self):
        q = NotificationQueue()
        for i in range(5):
            q.enqueue(i)
        items = q.drain()
        assert items == [0, 1, 2, 3, 4]
        assert q.is_empty()

    def test_size(self):
        q = NotificationQueue()
        for i in range(3):
            q.enqueue(i)
        assert q.size() == 3


# ─── Stack Tests ──────────────────────────────────────────────────────────────
class TestTaskHistoryStack:
    def test_push_pop_lifo(self):
        s = TaskHistoryStack()
        s.push("first")
        s.push("second")
        assert s.pop() == "second"
        assert s.pop() == "first"

    def test_peek(self):
        s = TaskHistoryStack()
        s.push("only")
        assert s.peek() == "only"
        assert s.size() == 1

    def test_is_empty(self):
        s = TaskHistoryStack()
        assert s.is_empty()
        s.push("x")
        assert not s.is_empty()

    def test_pop_empty_raises(self):
        s = TaskHistoryStack()
        with pytest.raises(IndexError):
            s.pop()

    def test_max_size_eviction(self):
        s = TaskHistoryStack(max_size=3)
        for i in range(5):
            s.push(i)
        assert s.size() == 3
        # Oldest (0, 1) evicted; stack should have [2, 3, 4]
        assert s.pop() == 4

    def test_history_newest_first(self):
        s = TaskHistoryStack()
        s.push("a")
        s.push("b")
        s.push("c")
        assert s.history() == ["c", "b", "a"]


# ─── HashMap Tests ─────────────────────────────────────────────────────────────
class TestSessionHashMap:
    def test_set_and_get(self):
        hm = SessionHashMap()
        data = SessionData(user_id="u1", email="u@x.com", role="employee")
        hm.set("sess-1", data)
        result = hm.get("sess-1")
        assert result is not None
        assert result.user_id == "u1"

    def test_get_nonexistent(self):
        hm = SessionHashMap()
        assert hm.get("no-such-session") is None

    def test_delete(self):
        hm = SessionHashMap()
        data = SessionData(user_id="u2", email="u2@x.com", role="admin")
        hm.set("sess-2", data)
        assert hm.delete("sess-2") is True
        assert hm.get("sess-2") is None

    def test_exists(self):
        hm = SessionHashMap()
        data = SessionData(user_id="u3", email="u3@x.com", role="manager")
        hm.set("sess-3", data)
        assert hm.exists("sess-3")
        assert not hm.exists("sess-99")

    def test_expired_session_returns_none(self):
        hm = SessionHashMap()
        data = SessionData(
            user_id="u4", email="u4@x.com", role="employee",
            expires_at=datetime.utcnow() - timedelta(hours=1),  # already expired
        )
        hm.set("sess-4", data)
        assert hm.get("sess-4") is None

    def test_purge_expired(self):
        hm = SessionHashMap()
        expired = SessionData(user_id="u5", email="u5@x.com", role="employee",
                              expires_at=datetime.utcnow() - timedelta(seconds=1))
        valid = SessionData(user_id="u6", email="u6@x.com", role="employee")
        hm.set("expired", expired)
        hm.set("valid", valid)
        purged = hm.purge_expired()
        assert purged == 1
        assert hm.count() == 1


# ─── Priority Queue Tests ──────────────────────────────────────────────────────
class TestTaskPriorityQueue:
    def test_push_and_pop_order(self):
        pq = TaskPriorityQueue()
        pq.push_task("low", TaskPriority.LOW, None)
        pq.push_task("critical", TaskPriority.CRITICAL, None)
        pq.push_task("medium", TaskPriority.MEDIUM, None)
        pq.push_task("high", TaskPriority.HIGH, None)

        result = pq.pop_highest_priority()
        assert result.task_id == "critical"

    def test_peek(self):
        pq = TaskPriorityQueue()
        pq.push_task("t1", TaskPriority.HIGH, None)
        assert pq.peek().task_id == "t1"
        assert pq.size() == 1

    def test_pop_empty_raises(self):
        pq = TaskPriorityQueue()
        with pytest.raises(IndexError):
            pq.pop_highest_priority()

    def test_pop_all_sorted(self):
        pq = TaskPriorityQueue()
        pq.push_task("t-low", TaskPriority.LOW, None)
        pq.push_task("t-critical", TaskPriority.CRITICAL, None)
        pq.push_task("t-high", TaskPriority.HIGH, None)

        result = pq.pop_all_sorted()
        assert result[0].task_id == "t-critical"
        assert result[-1].task_id == "t-low"

    def test_due_date_tiebreaker(self):
        pq = TaskPriorityQueue()
        earlier = datetime(2026, 1, 1)
        later = datetime(2026, 6, 1)
        pq.push_task("later", TaskPriority.HIGH, later)
        pq.push_task("earlier", TaskPriority.HIGH, earlier)
        result = pq.pop_highest_priority()
        assert result.task_id == "earlier"


# ─── Graph Tests ───────────────────────────────────────────────────────────────
class TestDependencyGraph:
    def test_add_nodes_and_edges(self):
        g = DependencyGraph()
        g.add_dependency("A", "B")
        g.add_dependency("B", "C")
        assert "A" in g.nodes()
        assert "B" in g.get_dependents("A")

    def test_topological_sort(self):
        g = DependencyGraph()
        g.add_dependency("db_setup", "api_dev")
        g.add_dependency("api_dev", "testing")
        g.add_dependency("testing", "deployment")
        order = g.topological_sort()
        assert order.index("db_setup") < order.index("api_dev")
        assert order.index("api_dev") < order.index("testing")
        assert order.index("testing") < order.index("deployment")

    def test_cycle_detection(self):
        g = DependencyGraph()
        g.add_dependency("A", "B")
        g.add_dependency("B", "C")
        with pytest.raises(ValueError, match="circular"):
            g.add_dependency("C", "A")   # Would create A → B → C → A cycle

    def test_has_cycle_false(self):
        g = DependencyGraph()
        g.add_dependency("X", "Y")
        assert not g.has_cycle()

    def test_get_prerequisites(self):
        g = DependencyGraph()
        g.add_dependency("A", "B")
        g.add_dependency("B", "C")
        prereqs = g.get_prerequisites("C")
        assert "B" in prereqs

    def test_get_all_prerequisites_transitive(self):
        g = DependencyGraph()
        g.add_dependency("A", "B")
        g.add_dependency("B", "C")
        g.add_dependency("C", "D")
        all_prereqs = g.get_all_prerequisites("D")
        assert {"A", "B", "C"}.issubset(all_prereqs)

    def test_to_dict(self):
        g = DependencyGraph()
        g.add_dependency("X", "Y")
        d = g.to_dict()
        assert "Y" in d["X"]
