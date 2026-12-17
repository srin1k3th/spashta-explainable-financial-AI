"""Pass checks for the shared hash-linked record (P12, record part)."""
import numpy as np

from helpers import interaction_stub, random_rows
from loans.core.counted import CountedSocket
from loans.core.explain import Engine
from record.chain import RecordChain, loans_entry, replay_loans


def _engine():
    sock = CountedSocket(interaction_stub())
    pool = random_rows(3000, seed=11)
    z = sock.score(pool, decision_id="setup")
    return Engine(sock, pool, float(np.quantile(z, 0.55)), model_name="STUB", model_label="stub", rerun=False), pool


def test_chain_verifies_and_detects_one_byte_change(tmp_path):
    chain = RecordChain(tmp_path / "records.jsonl")
    for i in range(3):
        chain.append({"flow": "recs", "n": i, "note": "synthetic"})
    ok, bad = chain.verify()
    assert ok and bad is None
    lines = (tmp_path / "records.jsonl").read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace('"n":1', '"n":7')
    (tmp_path / "records.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, bad = RecordChain(tmp_path / "records.jsonl").verify()
    assert not ok and bad == 1


def test_loans_record_and_replay(tmp_path):
    eng, pool = _engine()
    x = next(r for r in pool if eng.score(r) >= eng.threshold)
    d = eng.explain(x, applicant_id="A1")
    chain = RecordChain(tmp_path / "records.jsonl")
    rec = chain.append(loans_entry(d, x))
    assert rec["body"]["model_version_hash"] == eng.sock.version_hash
    assert rec["prev_hash"] == "0" * 64
    assert replay_loans(rec, eng.sock.adapter)["matches"] is True
    # a different model version is refused, not silently re-scored
    other = interaction_stub(seed=9)
    assert replay_loans(rec, other)["matches"] is False
