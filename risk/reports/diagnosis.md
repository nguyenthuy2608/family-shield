# Diagnosis – run 20261129-024804-scenario-capacity (dev)

primary = **0.8569** · gates: a1_recall PASS, fpr PASS, latency PASS, hard_negatives PASS

## FN (scam sessions not reaching HIGH) – gate a1_recall: pass

89 rows.

Top slices:
- `scenario=B4` rate 0.289 (28/97) → is_new_recipient, pasted_account, amount_vs_user_median
- `signal:cum_out_to_balance=absent` rate 0.081 (83/1020) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:amount_to_balance=absent` rate 0.072 (84/1162) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs caught scam rows (most negative = what they lack):
- recipient_account_age_days: -1.028
- recipient_flagged: -0.929
- recipient_is_registered_org: -0.793
- amount_vs_user_p90: -0.665
- amount_vs_user_max: -0.495

Examples:
- B4 s57 step 1: score 40 MEDIUM codes ['NEW_RECIPIENT', 'NEW_DEVICE'] missing ['is_new_recipient', 'amount_vs_user_median']
- A3 s145 step 1: score 29 LOW codes ['ON_CALL_DURING_TRANSFER'] missing ['amount_vs_user_median', 'is_new_recipient']
- B4 s163 step 1: score 29 LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['is_new_recipient', 'amount_vs_user_median']

## FP (negatives reaching HIGH) – gate fpr: pass

316 rows.

Top slices:
- `signal:coached=present` rate 0.708 (97/137) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:is_new_recipient=present` rate 0.087 (131/1511) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `scenario=N3` rate 0.171 (52/305) → hard negative: compare its params in scenarios.yaml with the scam it resembles

ΔSHAP vs all negatives (what pushes these rows up):
- recipient_is_registered_org: 1.177
- recipient_account_age_days: 0.836
- pasted_account: 0.533
- amount_vs_user_max: 0.501
- amount_vs_user_p90: 0.495

Examples:
- normal n978 step 1: score 80 CRITICAL codes ['COACHING_SIGNS', 'UNUSUAL_AMOUNT'] missing []
- normal n1299 step 1: score 80 CRITICAL codes ['COACHING_SIGNS', 'TOPUP_THEN_OUT'] missing []
- normal n1341 step 1: score 81 CRITICAL codes ['COACHING_SIGNS', 'NEW_RECIPIENT'] missing []

## Case bank missed (record only — not for tuning)

- C14 B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C23 B2: max LOW codes ['UNUSUAL_AMOUNT'] missing []
- C24 B2: max MEDIUM codes [] missing []
- C14-hungup B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14-oldacct B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C23-hungup B2: max LOW codes ['UNUSUAL_AMOUNT'] missing []
- C23-oldacct B2: max LOW codes ['UNUSUAL_AMOUNT'] missing []
- C24-hungup B2: max MEDIUM codes [] missing []
- C24-oldacct B2: max MEDIUM codes [] missing []
