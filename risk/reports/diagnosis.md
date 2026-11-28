# Diagnosis – run 20261129-011537-hn-weight3 (dev)

primary = **0.7011** · gates: a1_recall PASS, fpr PASS, latency PASS, hard_negatives FAIL

## FN (scam sessions not reaching HIGH) – gate a1_recall: pass

64 rows.

Top slices:
- `scenario=B4` rate 0.229 (19/83) → is_new_recipient, pasted_account, amount_vs_user_median
- `signal:cum_out_to_balance=absent` rate 0.053 (54/1023) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:amount_to_balance=absent` rate 0.045 (54/1199) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs caught scam rows (most negative = what they lack):
- recipient_account_age_days: -1.32
- recipient_flagged: -1.145
- recipient_report_count: -0.902
- cum_out_to_balance: -0.702
- remote_access_app: -0.489

Examples:
- A1 s25 step 1: score 43 MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO', 'NEW_DEVICE'] missing ['on_call', 'is_new_recipient']
- A2 s180 step 1: score 15 LOW codes [] missing ['remote_access_app', 'rapid_debits']
- A2 s180 step 2: score 29 LOW codes [] missing ['remote_access_app', 'rapid_debits', 'is_new_recipient']

## FP (negatives reaching HIGH) – gate fpr: pass

697 rows.

Top slices:
- `signal:cum_out_to_balance=present` rate 0.217 (253/1164) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:amount_to_balance=present` rate 0.224 (242/1080) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint
- `signal:pasted_account=present` rate 0.151 (247/1635) → noise rate of this signal on normal rows (NORMAL_NOISE) or its weight via monotone constraint

ΔSHAP vs all negatives (what pushes these rows up):
- amount_vs_user_median: 1.168
- pasted_account: 1.016
- cum_out_to_balance: 0.969
- recipient_account_age_days: 0.798
- log_amount: 0.663

Examples:
- normal n1341 step 1: score 77 HIGH codes ['NEW_RECIPIENT', 'COACHING_SIGNS'] missing []
- normal n3013 step 1: score 60 HIGH codes ['ESCALATING_CHAIN', 'UNUSUAL_AMOUNT'] missing []
- normal n4092 step 1: score 62 HIGH codes ['NEW_RECIPIENT'] missing []

## Case bank missed (record only — not for tuning)

- C13 B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14 B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C20 X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C21 X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C23 B2: max LOW codes ['HIGH_AMOUNT_RATIO'] missing []
- C11-hungup A3: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['on_call']
- C12-hungup A3: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['on_call']
- C13-hungup B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C13-oldacct B4: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14-hungup B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C14-oldacct B4: max LOW codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing []
- C20-hungup X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C20-oldacct X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C21-hungup X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C21-oldacct X1: max MEDIUM codes ['UNUSUAL_AMOUNT', 'HIGH_AMOUNT_RATIO'] missing ['family_alert_24h']
- C23-hungup B2: max LOW codes ['HIGH_AMOUNT_RATIO'] missing []
- C23-oldacct B2: max LOW codes ['HIGH_AMOUNT_RATIO'] missing []
