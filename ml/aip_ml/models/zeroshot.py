"""Zero-shot baselines (AIP-3): perplexity and Binoculars (Hans et al., 2024).

Needs `torch` and `transformers` and a GPU or patience (see requirements-gpu.txt). Not run in
the development container (no model downloads there); `tests/test_zeroshot_math.py` checks
the score formulas with fake logits.

Both methods give a single binary score (higher = more likely AI). They cannot separate
"ai" from "ai_humanized", so for H1 they are compared on the binary task only
(TPR at 1% FPR, AUROC); macro-F1 is reported for the three-class models.

Model suggestions (multilingual, so that Russian and Kazakh are covered):
  perplexity:  Qwen/Qwen2.5-1.5B  (or any causal LM covering ru/kk)
  binoculars:  observer Qwen/Qwen2.5-1.5B, performer Qwen/Qwen2.5-1.5B-Instruct
The original Binoculars pair is falcon-7b / falcon-7b-instruct (English).
"""
from __future__ import annotations

import numpy as np


def _load(name: str, device: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        name, torch_dtype=torch.bfloat16 if device.startswith("cuda") else torch.float32).to(device).eval()
    return tok, model


def log_ppl_from_logits(logits: np.ndarray, ids: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Mean negative log-likelihood per text. logits [B,T,V] predict ids shifted by one."""
    lg = logits[:, :-1]
    tgt = ids[:, 1:]
    m = mask[:, 1:].astype(float)
    lse = np.log(np.exp(lg - lg.max(-1, keepdims=True)).sum(-1)) + lg.max(-1)
    nll = lse - np.take_along_axis(lg, tgt[..., None], -1)[..., 0]
    return (nll * m).sum(1) / np.maximum(m.sum(1), 1)


def cross_ppl_from_logits(obs: np.ndarray, perf: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Binoculars cross-perplexity (as in the authors' reference code): cross-entropy of the
    performer's log-probabilities under the observer's next-token distribution, averaged
    over tokens."""
    o, p = obs[:, :-1], perf[:, :-1]
    m = mask[:, 1:].astype(float)
    o_soft = np.exp(o - o.max(-1, keepdims=True))
    o_soft /= o_soft.sum(-1, keepdims=True)
    p_logsm = p - (np.log(np.exp(p - p.max(-1, keepdims=True)).sum(-1, keepdims=True)) + p.max(-1, keepdims=True))
    x = -(o_soft * p_logsm).sum(-1)
    return (x * m).sum(1) / np.maximum(m.sum(1), 1)


class Perplexity:
    """Score = -log perplexity (AI text tends to have LOW perplexity, so higher = more AI)."""

    def __init__(self, model_name: str, device: str = "cuda", max_tokens: int = 512):
        self.tok, self.model = _load(model_name, device)
        self.device, self.max_tokens = device, max_tokens

    def score(self, texts: list[str], batch: int = 8) -> np.ndarray:
        import torch
        out = []
        for i in range(0, len(texts), batch):
            enc = self.tok(texts[i:i + batch], return_tensors="pt", padding=True, truncation=True,
                           max_length=self.max_tokens).to(self.device)
            with torch.no_grad():
                lg = self.model(**enc).logits.float().cpu().numpy()
            out.append(-log_ppl_from_logits(lg, enc["input_ids"].cpu().numpy(), enc["attention_mask"].cpu().numpy()))
        return np.concatenate(out)


class Binoculars:
    """Binoculars score B = log PPL(performer) / cross-PPL(observer, performer), following the
    authors' reference implementation. Low B means AI-like text, so we return -B
    (higher = more AI)."""

    def __init__(self, observer: str, performer: str, device: str = "cuda", max_tokens: int = 512):
        self.tok, self.obs = _load(observer, device)
        _, self.perf = _load(performer, device)
        self.device, self.max_tokens = device, max_tokens

    def score(self, texts: list[str], batch: int = 4) -> np.ndarray:
        import torch
        out = []
        for i in range(0, len(texts), batch):
            enc = self.tok(texts[i:i + batch], return_tensors="pt", padding=True, truncation=True,
                           max_length=self.max_tokens).to(self.device)
            with torch.no_grad():
                o = self.obs(**enc).logits.float().cpu().numpy()
                p = self.perf(**enc).logits.float().cpu().numpy()
            ids, m = enc["input_ids"].cpu().numpy(), enc["attention_mask"].cpu().numpy()
            out.append(-(log_ppl_from_logits(p, ids, m) / cross_ppl_from_logits(o, p, m)))
        return np.concatenate(out)


def binary_to_probs(scores: np.ndarray, thr: float, scale: float = 1.0) -> np.ndarray:
    """Map a binary AI score to pseudo three-class probabilities (human vs 'AI' split evenly)
    so the same evaluation code can be used; only binary metrics are meaningful."""
    p_ai = 1 / (1 + np.exp(-(scores - thr) / scale))
    return np.stack([1 - p_ai, p_ai / 2, p_ai / 2], 1)
