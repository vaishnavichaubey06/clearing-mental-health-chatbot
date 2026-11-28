# V4 25-label emotion classifier

3-seed RoBERTa-base ensemble, EmoPillars pretraining then GoEmotions fine-tuning.
Test (human-annotated GoEmotions only): macro-F1 0.5568, micro-F1 0.6098.

Covers 25 GoEmotions-style labels, not the 25 originally requested; 12 requested emotions are unsupported by these datasets (see dataset_provenance_and_label_audit.json).
Weak classes: realization, disappointment, nervousness, annoyance. Small classes have very few test examples, so their scores are noisy.

Usage: `import inference; inference.predict_emotions('text')`

Outputs are text-emotion probabilities, not clinical diagnoses or risk assessments.
