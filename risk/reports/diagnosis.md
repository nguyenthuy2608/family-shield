# Diagnosis – run 20261129-015210-monotone-novelty (dev)

primary = **0.8337** · gates: a1_recall PASS, fpr PASS, latency PASS, hard_negatives PASS

## FN (scam sessions not reaching HIGH) – gate a1_recall: pass

82 rows.

Top slices:
- `scenario=B4` rate 0.268 (26/97) → is_new_recipient, pasted_account, amount_vs_user_median
- `signal:cum_out_to_balance=absent` rate 0.074 (76/1020) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:amount_to_balance=absent` rate 0.065 (76/1162) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs caught scam rows (most negative = what they lack):
- recipient_account_age_days: -1.004
- recipient_is_registered_org: -0.91
- recipient_flagged: -0.9
- amount_vs_user_p90: -0.569
- amount_vs_user_max: -0.467

Examples:
- B4 s57 step 1: score 36 MEDIUM codes ['NEW_RECIPIENT', 'NEW_DEVICE'] missing ['is_new_recipient', 'amount_vs_user_median']
- A3 s145 step 1: score 29 LOW codes ['ON_CALL_DURING_TRANSFER'] missing ['amount_vs_user_median', 'is_new_recipient']
- B4 s163 step 1: score 27 LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['is_new_recipient', 'amount_vs_user_median']

## FP (negatives reaching HIGH) – gate fpr: pass

322 rows.

Top slices:
- `signal:coached=present` rate 0.715 (98/137) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:is_new_recipient=present` rate 0.085 (129/1511) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:pasted_account=present` rate 0.053 (87/1652) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs all negatives (what pushes these rows up):
- recipient_is_registered_org: 0.983
- recipient_account_age_days: 0.921
- pasted_account: 0.573
- amount_vs_user_max: 0.49
- coached: 0.441

Examples:
- normal n978 step 1: score 80 CRITICAL codes ['COACHING_SIGNS', 'UNUSUAL_AMOUNT'] missing []
- normal n1299 step 1: score 80 CRITICAL codes ['COACHING_SIGNS', 'TOPUP_THEN_OUT'] missing []
- normal n1341 step 1: score 82 CRITICAL codes ['COACHING_SIGNS', 'NEW_RECIPIENT'] missing []

## Case bank missed (record only — not for tuning)

- C13 B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14 B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C21 X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C23 B2: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C24 B2: max MEDIUM codes [] missing []
- C11-hungup A3: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['on_call']
- C13-hungup B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C13-oldacct B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14-hungup B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14-oldacct B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C21-hungup X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C21-oldacct X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C23-hungup B2: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C23-oldacct B2: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C24-hungup B2: max MEDIUM codes [] missing []
- C24-oldacct B2: max MEDIUM codes [] missing []
