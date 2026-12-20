"""Workstream HC, step HC11: the final report (`scripts/hc_report.py --final`, `src/hc_final_report.py`).

Checks on the report rendered from the real records (results/hc/, compress_h/, results/h/):
  - every numeric token of the text was produced by a formatter, and every produced number traces to a JSON leaf
    (file + JSON pointer) or to a derivation whose operands are JSON leaves, re-read from disk;
  - the checker itself rejects an untraced number, a changed source value and a wrong pointer (planted faults);
  - optimal / optimum appears only in a sentence with "loop fixed point" or "budget reached", and the verdict
    wording of plan section 1 is present;
  - every noisy VQE number carries "(optimistic for VQE)"; every arXiv identifier carries the not-re-verified mark;
  - the CLI writes the report and its check record only where it is told to.
"""
from __future__ import annotations

import copy
import json
import pathlib
import re
import sys

import pytest

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))
sys.path.insert(0, str(STUDY / "scripts"))

import hc_final_report as FR                                     # noqa: E402
import hc_report as HR                                           # noqa: E402


@pytest.fixture(scope="module")
def rendered():
    N = FR.Numbers()
    text, facts = FR.build(N)
    return text, facts, N


def test_every_number_traces_to_a_json_key(rendered):
    text, _, N = rendered
    tokens, bad = FR.scan(text, N.records)
    assert bad == [], bad
    assert len(tokens) == len(N.records) > 0
    assert FR.verify_records(N.records) == []

    def leaves(t):
        if "file" in t:
            yield t
        for o in t.get("operands", []):
            yield from leaves(o)

    for r in N.records:
        for lf in leaves(r["trace"]):
            assert lf["file"].startswith(FR.ALLOWED_ROOTS), lf
            assert lf["pointer"].startswith("/"), lf
    # an independent re-read of every direct leaf, without the module's resolver cache
    cache = {}
    for r in N.records:
        t = r["trace"]
        if "file" not in t:
            continue
        if t["file"] not in cache:
            cache[t["file"]] = json.loads((STUDY / t["file"]).read_text())
        obj = cache[t["file"]]
        for part in t["pointer"].split("/")[1:]:
            k = part.replace("~1", "/").replace("~0", "~")
            obj = obj[int(k)] if isinstance(obj, list) else obj[k]
        assert float(obj) == float(r["value"]), (r["token"], t)


def test_checker_rejects_planted_faults(rendered):
    text, _, N = rendered
    # an untraced number in prose
    _, bad = FR.scan(text + "\nThe loop saved 123457 gates.\n", N.records)
    assert any(b.startswith("123457") for b in bad)
    # a number that appears more often than it was rendered
    tok = N.records[0]["token"]
    _, bad = FR.scan(text + f"\nagain {tok} and {tok} and {tok}\n" * 400, N.records)
    assert any(b.startswith(tok + " ") for b in bad)
    # a recorded value that no longer matches its source, a wrong pointer, a file outside the allowed roots
    leaf = next(r for r in N.records if "file" in r["trace"])
    for edit in ("value", "pointer", "file"):
        recs = copy.deepcopy([leaf])
        if edit == "value":
            recs[0]["value"] = recs[0]["value"] + 1
        elif edit == "pointer":
            recs[0]["trace"]["pointer"] = recs[0]["trace"]["pointer"] + "/no_such_key"
        else:
            recs[0]["trace"]["file"] = "data/elsewhere.json"
        assert FR.verify_records(recs), edit
    # a derivation whose operand changed
    der = next(r for r in N.records if r["trace"].get("op") == "sub")
    recs = copy.deepcopy([der])
    recs[0]["trace"]["operands"][0]["pointer"] = recs[0]["trace"]["operands"][1]["pointer"]
    assert FR.verify_records(recs)


def test_numbers_only_from_allowed_roots():
    N = FR.Numbers()
    with pytest.raises(SystemExit):
        N.get("data/device_specs_2026-11-28.json", "x")
    with pytest.raises(SystemExit):
        N.i(3)                                  # a bare value has no source


def test_optimal_only_with_qualifier(rendered):
    text, facts, _ = rendered
    assert FR.optimal_violations(text) == []
    assert any(q in text for q in FR.QUALIFIERS)
    for t, v in facts["verdicts"].items():
        assert v in FR.VERDICT_WORDS
    for line in facts["verdict_lines"]:
        assert any(q in line for q in FR.QUALIFIERS), line
    # the check itself
    assert FR.optimal_violations("This circuit is optimal.") == ["This circuit is optimal."]
    assert FR.optimal_violations("The optimum level was reached.")
    assert FR.optimal_violations("Optimality is not claimed. The verdict is budget reached.")
    assert FR.optimal_violations("Best count at budget reached; it is not claimed optimal beyond that.") == [
        "it is not claimed optimal beyond that."]
    assert FR.optimal_violations("Not optimal beyond the qualifier budget reached.") == []
    assert FR.optimal_violations("At the loop fixed point the count is optimal within the loop.") == []
    assert FR.optimal_violations("key n_distinct_certified_optimal_support") == []   # an identifier, not the word


def test_best_count_next_to_lower_bound(rendered):
    text, facts, _ = rendered
    assert len(facts["bound_lines"]) == 4
    for line in facts["bound_lines"]:
        assert "best proven lower bound" in line and "gap" in line, line
    sec = text.split("### 4.2", 1)[1].split("### 4.3", 1)[0]
    rows = [l for l in sec.split("\n") if l.startswith("| duplicated flux") or l.startswith("| spin network")]
    assert len(rows) == 64
    assert all(l.rstrip().endswith("| none proven | not defined |") for l in rows)


def test_noisy_vqe_numbers_are_labelled(rendered):
    text, _, N = rendered
    assert N.noisy_uses > 0
    assert text.count(FR.OPT) >= N.noisy_uses
    sec = text.split("## 8.", 1)[1].split("## 9.", 1)[0]
    # every energy +- se and every P0 in the noisy VQE tables is followed by the label
    assert not re.search(r"\d ± \d+\.\d+(?!\d)(?! \(optimistic for VQE\))", sec)
    for line in sec.split("\n"):
        if line.startswith("| ") and " ± " in line:
            assert line.count(" ± ") <= line.count(FR.OPT), line
    for r in N.records:
        if r["noisy"]:
            assert r["token"] in sec


def test_both_best_cell_rules_and_their_difference(rendered):
    text, facts, _ = rendered
    sec = text.split("### 8.2", 1)[1].split("## 9.", 1)[0]
    assert "| original |" in sec and "| ground state only |" in sec
    # the two rules differ at 2x3 B=1 (partner state), for both circuit families, and nowhere else
    keys = sorted({k for k, _ in facts["rules_differ"]})
    assert keys and all(k.startswith("2x3|") and k.endswith("|B=1") for k in keys), keys
    assert {fam for _, fam in facts["rules_differ"]} == {"H3", "hc_v1"}


MARK_RE = re.compile(r"arXiv:(\d{4}\.\d{4,5}|[a-z-]+/\d{7}) (\(identifier not yet re-verified\)|"
                     r"\(verified on arXiv (\d{4}-\d{2}-\d{2})\))")


def _lit(text):
    return text.split("## 9.", 1)[1].split("## 10.", 1)[0]


def test_literature_marks_follow_the_arxiv_record(rendered):
    """Real record: every cited identifier that results/hc/final/arxiv_verified.json lists with found = true carries
    '(verified on arXiv <checked_utc date>)'; any other keeps the not-re-verified mark."""
    text, facts, _ = rendered
    assert facts["arxiv_ids"]
    rec_path = STUDY / FR.ARXIV_VERIFIED
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {"entries": {}, "checked_utc": ""}
    date = rec["checked_utc"][:10]
    sec = _lit(text)
    marks = {m.group(1): m.group(2) for m in MARK_RE.finditer(sec)}
    assert len(re.findall(r"arXiv:", sec)) == len(MARK_RE.findall(sec))     # every identifier carries one mark
    for aid in facts["arxiv_ids"]:
        if rec["entries"].get(aid, {}).get("found") is True:
            assert marks[aid] == f"(verified on arXiv {date})", aid
        else:
            assert marks[aid] == FR.UNVERIFIED, aid


def test_literature_partial_record_keeps_old_mark(tmp_path):
    """Planted record: one identifier found, one found = false, the rest missing; only the first is marked verified,
    the intro names the others, and the generator's mark check still passes."""
    ids = FR.plan_literature(FR.plan_text())[1]
    assert len(ids) >= 3
    rec = {"checked_utc": "2026-01-02T03:04:05Z", "method": "test",
           "entries": {ids[0]: {"found": True}, ids[1]: {"found": False}}}
    p = tmp_path / "arxiv.json"
    p.write_text(json.dumps(rec))
    text, facts, check, _ = FR.generate(None, write=False, arxiv_record=str(p))
    sec = _lit(text)
    marks = {m.group(1): m.group(2) for m in MARK_RE.finditer(sec)}
    assert marks[ids[0]] == "(verified on arXiv 2026-01-02)"
    assert all(marks[a] == FR.UNVERIFIED for a in ids[1:])
    assert facts["arxiv_unverified"] == ids[1:]
    intro = sec.split("\n- ", 1)[0]
    assert all(f"`{a}`" in intro for a in ids[1:]) and f"`{ids[0]}`" not in intro
    assert check["status"] == "PASS"
    # no record at all: every identifier keeps the old mark
    text, facts, _, _ = FR.generate(None, write=False, arxiv_record=str(tmp_path / "absent.json"))
    assert all(m.group(2) == FR.UNVERIFIED for m in MARK_RE.finditer(_lit(text)))
    assert facts["arxiv_unverified"] == ids
    # a malformed date is refused
    rec["checked_utc"] = "yesterday"
    p.write_text(json.dumps(rec))
    with pytest.raises(SystemExit):
        FR.generate(None, write=False, arxiv_record=str(p))


def test_own_records_are_not_number_sources():
    N = FR.Numbers()
    for rel in (FR.CHECK_OUT, FR.ARXIV_VERIFIED):
        with pytest.raises(SystemExit):
            N.load(rel)


def test_levels_md_attached(rendered):
    text, _, _ = rendered
    sec = text.split("## 10.", 1)[1].split("## 11.", 1)[0]
    assert FR.LEVELS_MD in sec and FR.sha256_rel(FR.LEVELS_MD) in sec


def test_cli_final_writes_only_where_told(tmp_path):
    out, chk = tmp_path / "report.md", tmp_path / "check.json"
    assert HR.main(["--final", "--out", str(out), "--check-out", str(chk)]) == 0
    text = out.read_text()
    rec = json.loads(chk.read_text())
    assert rec["status"] == "PASS" and rec["n_records"] == len(rec["records"]) > 0
    assert FR.verify_records(rec["records"]) == []
    _, bad = FR.scan(text, rec["records"])
    assert bad == []
    with pytest.raises(SystemExit):
        HR.main(["--final"])                    # --out is required
    with pytest.raises(SystemExit):
        HR.main([])                             # one of --round / --final is required
