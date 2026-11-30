"""Memory write / update / delete logic and the episodic score, with the LLM and embedder stubbed out
(no model calls, nothing is written to logs/calls.jsonl)."""
import datetime as dt

import numpy as np
import pytest

import memory


def fake_vec(text):
    rng = np.random.default_rng(abs(hash(text)) % (2 ** 32))
    v = rng.normal(size=384).astype(np.float32)
    return v / np.linalg.norm(v)


@pytest.fixture
def ltm(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_DIR", tmp_path)
    monkeypatch.setattr(memory, "embed", lambda texts, **kw: np.stack([fake_vec(t) for t in texts]))
    monkeypatch.setattr(memory, "chat", lambda *a, **kw: "5")
    return memory.LongTermMemory("t", "hybrid_mem", user="U1", semantic=True, episodic=True, fresh=True)


CTX = {"config": "hybrid_mem", "user": "U1", "session": "A", "turn": 0}


def test_update_supersedes_old_record(ltm):
    ltm.add_fact("site", "Chennai", session="A", turn=3, date="2026-11-25", ctx=CTX)
    r = ltm.add_fact("site", "Hyderabad", session="B", turn=27, date="2026-11-30", ctx=CTX)
    assert r["superseded"] == ["SEM-A03-1"]
    assert ltm.current_fact("site")["value"] == "Hyderabad"
    statuses = {x["id"]: x["status"] for x in ltm.sem.records}
    assert statuses == {"SEM-A03-1": "superseded", "SEM-B27-1": "current"}
    # a stale record can never be retrieved
    q = fake_vec("site: Chennai")
    assert [x["id"] for x in ltm.search_semantic(q)] == ["SEM-B27-1"]


def test_forget_deletes_from_store_index_and_episodes_and_persists(ltm, tmp_path):
    ltm.add_fact("personal_mobile", "98400 12345", session="A", turn=7, date="2026-11-25", ctx=CTX)
    ltm.add_fact("contact_preference", "Teams chat", session="A", turn=8, date="2026-11-25", ctx=CTX)
    t = dt.datetime(2026, 11, 25, 10)
    ltm.add_episode('User said: "My personal mobile is 98400 12345"', kind="event", session="A", turn=7, ts=t, ctx=CTX)
    ltm.add_episode('User said: "I prefer Teams chat over phone calls."', kind="event", session="A", turn=8, ts=t, ctx=CTX)
    ltm.add_episode("Reflection: user can be reached on 9840012345", kind="reflection", session="A", turn=25,
                    ts=t, ctx=CTX, ep_id="RF-A1")
    out = ltm.forget(["personal", "mobile"], set())
    assert out == {"semantic_deleted": ["SEM-A07-1"], "episodes_deleted": ["EP-A07", "RF-A1"]}
    assert len(ltm.sem.records) == len(ltm.sem.vecs) == 1
    assert len(ltm.epi.records) == len(ltm.epi.vecs) == 1
    ltm.save()
    # restart: a new object reads only the files on disk
    again = memory.LongTermMemory("t", "hybrid_mem", user="U1", semantic=True, episodic=True)
    files = "".join(p.read_text() for p in (tmp_path / "t_hybrid_mem").glob("*.json"))
    assert "98400" not in files and "12345" not in files
    assert [r["id"] for r in again.sem.records] == ["SEM-A08-1"]


def test_episodic_score_combines_three_normalised_signals(ltm):
    now = dt.datetime(2026, 11, 30, 10)
    q = fake_vec("query")
    ltm.epi.records = [
        {"id": "old_important", "user": "U1", "ts": "2026-11-25T10:00:00", "importance": 9},
        {"id": "new_mundane", "user": "U1", "ts": "2026-11-30T09:58:00", "importance": 1},
        {"id": "other_user", "user": "U2", "ts": "2026-11-30T09:59:00", "importance": 10},
    ]
    ltm.epi.vecs = np.stack([q, -q, q])
    rows = {r["id"]: r for r in ltm.score(q, now, "equal")}
    assert "other_user" not in rows                       # filtered on the user field
    assert rows["old_important"]["recency"] == pytest.approx(memory.DECAY ** 120, rel=1e-3)
    # old_important: recency 0 + importance 1 + relevance 1 = 2;  new_mundane: 1 + 0 + 0 = 1
    assert rows["old_important"]["score"] == pytest.approx(2.0)
    assert rows["new_mundane"]["score"] == pytest.approx(1.0)
    heavy = {r["id"]: r["score"] for r in ltm.score(q, now, "relevance_heavy")}
    assert heavy["old_important"] == pytest.approx(0.5 * 0 + 0.5 * 1 + 2.0 * 1)
