import tokens
from chunker import chunk_doc, chunk_text


def test_overlap_is_token_counted():
    body = " ".join(f"word{i}" for i in range(2000))
    wins = chunk_text(body, 128, 0.15)
    overlap = round(128 * 0.15)
    for (s1, ids1), (s2, _) in zip(wins, wins[1:]):
        assert s2 - s1 == 128 - overlap
        assert len(ids1) == 128
    assert wins[-1][0] + len(wins[-1][1]) == len(tokens.encode(body))


def test_metadata_carried(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("---\ndoc_id: KB-T-1\ntitle: T\nversion: 2025\nvalid_from: 2025-01-01\n"
                 "valid_to: 2025-12-31\nstatus: superseded\n---\n# Intro\nhello world\n")
    c = chunk_doc(p, 128, 0.15)[0]
    assert (c.doc_id, c.version, c.status, c.section) == ("KB-T-1", "2025", "superseded", "Intro")
