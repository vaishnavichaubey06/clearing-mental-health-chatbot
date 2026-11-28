import json, os, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
HERE = os.path.dirname(os.path.abspath(__file__))
tok = AutoTokenizer.from_pretrained(os.path.join(HERE, "tokenizer"))
LABELS = json.load(open(os.path.join(HERE, "labels.json")))
THR = json.load(open(os.path.join(HERE, "thresholds.json")))
dev = "cuda" if torch.cuda.is_available() else "cpu"
MODELS = [AutoModelForSequenceClassification.from_pretrained(
              os.path.join(HERE, "models", d)).to(dev).eval()
          for d in sorted(os.listdir(os.path.join(HERE, "models")))]

def _probs(texts, bs=64):
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i + bs], truncation=True, max_length=64,
                  padding=True, return_tensors="pt").to(dev)
        with torch.no_grad():
            p = [torch.sigmoid(m(**enc).logits).float().cpu().numpy() for m in MODELS]
        out.append(np.mean(p, 0))
    return np.vstack(out)

def predict_emotions(text):
    p = _probs([text])[0]
    probs = {l: float(p[i]) for i, l in enumerate(LABELS)}
    detected = [{"emotion": l, "probability": probs[l], "threshold": THR[l]}
                for l in LABELS if probs[l] >= THR[l]]
    low_conf = len(detected) == 0
    if low_conf:
        top = max(probs, key=probs.get)
        detected = [{"emotion": top, "probability": probs[top], "threshold": THR[top]}]
    top3 = sorted(probs.items(), key=lambda kv: -kv[1])[:3]
    return {"probabilities": probs, "detected": detected, "top3": top3,
            "low_confidence": low_conf,
            "note": "Text-emotion probabilities only; not a clinical or mental-health assessment."}
