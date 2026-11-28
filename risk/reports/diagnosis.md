# Diagnosis – run 20261129-004839-confirm (dev)

primary = **0.8696** · gates: a1_recall PASS, fpr PASS, latency PASS

## FN (scam sessions not reaching HIGH) – gate a1_recall: pass

0 rows.

Top slices:

ΔSHAP vs caught scam rows (most negative = what they lack):

Examples:

## FP (negatives reaching HIGH) – gate fpr: pass

1051 rows.

Top slices:
- `signal:is_new_recipient=present` rate 0.322 (454/1409) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:amount_to_balance=present` rate 0.395 (424/1073) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:cum_out_to_balance=present` rate 0.395 (424/1073) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs all negatives (what pushes these rows up):
- is_new_recipient: 1.623
- cum_out_to_balance: 1.223
- log_amount: 0.86
- amount_vs_user_median: 0.555
- urgency_pressure: 0.276

Examples:
- normal n69 step 1: score 81 CRITICAL codes ['COACHING_SIGNS'] missing []
- normal n522 step 1: score 85 CRITICAL codes ['NEW_RECIPIENT'] missing []
- normal n926 step 1: score 73 HIGH codes ['COACHING_SIGNS'] missing []

