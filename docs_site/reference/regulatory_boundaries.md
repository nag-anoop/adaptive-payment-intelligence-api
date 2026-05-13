# Regulatory Boundaries

APIX is a bank-side decision-support API. It does not move money, hold funds, execute debits, register or modify mandates, collect UPI PINs, store payment credentials, pool funds, settle partner funds, issue wallet balances, or scrape bank accounts without consent.

Allowed MVP behavior:

- Predict single and batch recurring-payment risk.
- Recommend safe bank, customer, and retry actions.
- Generate nudges and explanations.
- Create non-execution handoffs into bank-controlled flows.
- Record auditable decision evidence.

All payment execution, authorization, mandate registration, mandate modification, debit initiation, grievance handling, and settlement must remain inside the regulated bank, PSP, TPAP, biller, or payment aggregator flow.
