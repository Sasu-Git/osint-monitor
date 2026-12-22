"""Synthetic-label tests of score_v3.score. No real labels, no key.json, no cases."""
import score_v3 as S

L, D, F, CT = "SAME_EPISODE", "DIFFERENT", "FOLLOW_UP_SAME_STORYLINE", "CANNOT_TELL"


def mk(n_s1, n_s2, n_s3):
    key, i = {}, 0
    for st, n in (("S1", n_s1), ("S2", n_s2), ("S3", n_s3)):
        for _ in range(n):
            i += 1
            key[f"LW{i:03d}"] = {"stratum": st, "p1_label": L if st == "S1" else ("DIFFERENT" if st == "S2" else "NOT_CANDIDATE")}
    return key


def test_bar_a_boundary():
    key = mk(40, 40, 0)
    ids = list(key)
    gold = {c: D for c in ids}
    for c in ids[:36]:           # 36/40 = 0.90 exactly: pass
        gold[c] = F
    r = S.score(key, gold, "t", 100)
    assert r["bar_A"]["k"] == 36 and r["bar_A"]["n"] == 40 and r["bar_A"]["verdict"] == "PASS"
    gold[ids[0]] = D             # 35/40: fail
    assert S.score(key, gold, "t", 100)["bar_A"]["verdict"] == "FAIL"


def test_cannot_tell_excluded_and_inconclusive():
    key = mk(4, 2, 0)
    ids = list(key)
    gold = {c: D for c in ids}
    for c in ids[:3]:
        gold[c] = F
    gold[ids[3]] = CT
    r = S.score(key, gold, "t", 10)["bar_A"]
    assert (r["k"], r["n"], r["cannot_tell_excluded"], r["verdict"]) == (3, 3, 1, "PASS")
    for c in ids[:4]:
        gold[c] = CT
    assert S.score(key, gold, "t", 10)["bar_A"]["verdict"] == "INCONCLUSIVE"


def test_bar_1_estimators():
    key = mk(10, 10, 2)
    ids = list(key)
    gold = {c: D for c in ids}
    for c in ids[:8]:
        gold[c] = F              # 8 true links, 2 false links in S1
    gold[ids[10]] = L            # one missed link in S2
    r = S.score(key, gold, "t", 100)
    sm, pw = r["bar_1"]["sample"], r["bar_1"]["pool_weighted"]
    assert sm["false_links"] == 2 and sm["n_owner_DIFFERENT"] == 2 + 9 + 2
    assert pw["false_links"] == 2 and abs(pw["est_owner_DIFFERENT_pairs_in_pool"] - (2 + 9 * 100 / 10)) < 0.1
    assert r["bar_1"]["gating_estimator"] == "OWNER REVIEW NEEDED"
    assert r["S2_missed_links"]["k"] == 1 and r["S3_controls"] == {D: 2}


def test_wilson():
    lo, hi = S.wilson(36, 40)
    assert 0.76 < lo < 0.78 and 0.95 < hi < 0.97


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
