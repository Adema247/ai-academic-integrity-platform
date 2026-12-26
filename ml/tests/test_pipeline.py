import json
import os
import subprocess
import sys

import numpy as np
import pytest

from aip_ml import metrics as M
from aip_ml.corpus import Record, check_leakage, deduplicate, save_jsonl, split, validate
from aip_ml.explain import explain_texts, global_importance
from aip_ml.features import FEATURE_NAMES, extract
from aip_ml.models.stylo_xgb import StyloXGB
from aip_ml.models.zeroshot import cross_ppl_from_logits, log_ppl_from_logits

from .toy import toy_corpus

ROOT = os.path.dirname(os.path.dirname(__file__))


def test_validation_rules():
    r = Record("x", "short", "human", "ru", "s", "t")
    errs = validate(r)
    assert any("shorter" in e for e in errs) and any("consent" in e for e in errs)
    r2 = Record("y", "word " * 100 + " mail me a@b.kz", "ai_humanized", "en", "s", "t", generator="g")
    errs2 = validate(r2)
    assert any("humanizer and parent_id" in e for e in errs2) and any("e-mail" in e for e in errs2)


def test_dedup_keeps_parent_child_pairs():
    base = "Студенты использовали метод анализа данных для оценки результатов эксперимента в лаборатории " * 10
    a = Record("a", base, "ai", "ru", "gen:x", "t", generator="x")
    dup = Record("b", base + " ещё", "ai", "ru", "gen:x", "t", generator="x")
    child = Record("c", base + " немного", "ai_humanized", "ru", "gen:x", "t", generator="x", humanizer="h", parent_id="a")
    kept, dropped = deduplicate([a, dup, child])
    assert [r.id for r in kept] == ["a", "c"] and dropped == [("b", "a")]


def test_split_has_no_leakage_and_holds_out_generator():
    recs = toy_corpus(6)
    sp = split(recs, holdout_generators=["qwen"], holdout_humanizers=["tool_b"])
    assert check_leakage(sp) == []
    assert all(r.generator == "qwen" or r.humanizer == "tool_b" for r in sp["unseen"])
    assert not any(r.generator == "qwen" for s in ("train", "dev", "test") for r in sp[s])
    for s in ("train", "test"):
        assert {r.lang for r in sp[s]} == {"en", "ru", "kk"}


def test_features_finite_and_language_aware():
    t = "Кроме того, важно отметить, что система работает. Таким образом, результат получен. " * 10
    f = extract(t, "ru")
    assert f.shape == (len(FEATURE_NAMES),) and np.isfinite(f).all()
    assert f[FEATURE_NAMES.index("connective_rate")] > 5
    assert extract(t, "en")[FEATURE_NAMES.index("connective_rate")] == 0


def test_metrics_known_values():
    y = np.array([0, 0, 0, 0, 1, 1, 2, 2])
    p = np.array([[.9, .05, .05], [.8, .1, .1], [.6, .3, .1], [.2, .7, .1],
                  [.1, .8, .1], [.3, .6, .1], [.1, .2, .7], [.5, .1, .4]])
    s = M.ai_score(p)
    thr = M.threshold_at_fpr(s[y == 0], 0.25)  # 1 of 4 humans may be flagged
    r = M.tpr_fpr_at(y, s, thr)
    assert r["fpr"] <= 0.25
    assert M.ece(y, np.eye(3)[y]) == 0.0
    assert abs(M.macro_f1(y, p) - (0.75 + 0.8 + 2 / 3) / 3) < 1e-9  # by hand: F1 .75, .8, .667
    fp = M.fpr_by_group(y, p, ["n", "n", "nn", "nn", "x", "x", "x", "x"], 0.5)
    assert fp["nn"]["fpr"] == 0.5 and fp["n"]["fpr"] == 0.0


def test_zero_shot_formulas():
    rng = np.random.default_rng(0)
    logits = rng.normal(size=(2, 6, 11))
    ids = rng.integers(0, 11, size=(2, 6))
    mask = np.ones((2, 6), int)
    nll = log_ppl_from_logits(logits, ids, mask)
    # reference computation with explicit softmax
    sm = np.exp(logits) / np.exp(logits).sum(-1, keepdims=True)
    ref = -np.log(np.take_along_axis(sm[:, :-1], ids[:, 1:, None], -1)[..., 0]).mean(1)
    assert np.allclose(nll, ref)
    # cross-ppl of a distribution with itself = its entropy
    x = cross_ppl_from_logits(logits, logits, mask)
    ent = -(sm[:, :-1] * np.log(sm[:, :-1])).sum(-1).mean(1)
    assert np.allclose(x, ent)


@pytest.fixture(scope="module")
def trained():
    sp = split(toy_corpus(10), holdout_generators=["qwen"])
    col = lambda rs: ([r.text for r in rs], [r.lang for r in rs], [r.label for r in rs])
    m = StyloXGB(n_estimators=120).fit(*col(sp["train"]), dev=col(sp["dev"]))
    return m, sp, col


def test_stylo_xgb_learns_toy_task_and_explains(trained):
    m, sp, col = trained
    t, l, y = col(sp["test"])
    p = m.predict_proba(t, l)
    assert np.allclose(p.sum(1), 1)
    assert M.macro_f1(M.to_idx(y), p) > 0.8  # toy styles are easy by construction
    ex = explain_texts(m, t[:3], l[:3])
    assert len(ex) == 3 and ex[0]["reasons"] and "proof" in ex[0]["note"]
    imp = global_importance(m, t, l)
    assert imp[0][1] >= imp[-1][1]


def test_end_to_end_scripts(tmp_path):
    raw = tmp_path / "raw.jsonl"
    save_jsonl(toy_corpus(8), str(raw))
    env = {**os.environ, "PYTHONPATH": ROOT}
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    run("scripts/build_corpus.py", str(raw), "--version", "toy", "--out", str(tmp_path / "c"),
        "--holdout-generators", "qwen")
    assert (tmp_path / "c" / "DATA_CARD.md").exists()
    run("scripts/train_stylo.py", "--corpus", str(tmp_path / "c"), "--out", str(tmp_path / "runs" / "stylo_xgb"))
    d = tmp_path / "runs" / "stylo_xgb"
    out = run("-m", "aip_ml.evaluate", "--dev", str(d / "pred_dev.csv"), "--test", str(d / "pred_test.csv"),
              "--unseen", str(d / "pred_unseen.csv"), "--out", str(tmp_path / "res" / "h.json"), "--boot", "100")
    res = json.load(open(tmp_path / "res" / "h.json"))
    assert "stylo_xgb" in res and "robustness" in res["stylo_xgb"]["test"]
    assert "fpr_non_native_vs_native" in res["stylo_xgb"]["test"]
    assert "| stylo_xgb | test |" in out.stdout


def test_synthetic_corpus_valid_and_humanizers_change_text():
    import random

    from aip_ml.corpus import validate
    from aip_ml.synth import ai_text, humanize, synthetic_corpus
    recs = synthetic_corpus(n_per_topic=2, seed=3)
    assert not [e for r in recs for e in validate(r)]
    assert {r.lang for r in recs} == {"en", "ru", "kk"}
    assert {r.label for r in recs} == {"human", "ai", "ai_humanized"}
    rnd = random.Random(0)
    for lang in ("en", "ru", "kk"):
        src = ai_text(rnd, lang, "networks", "gen_x", 200)
        for tool in ("tool_a", "tool_b", "tool_c"):
            assert humanize(rnd, src, lang, tool) != src
