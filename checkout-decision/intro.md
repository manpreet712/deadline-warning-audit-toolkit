A retailer needs a release decision by 16:00. Use a synthetic k6-style export, an independent schedule and a client ledger. No live load is generated. All timestamps are exact milliseconds on a single clock. Every job must finish in strictly less than 300 ms from its planned arrival.

**Pass** means all twelve jobs provably met the rule. **Fail** means a violation is proved. Choose **Unknown** when the evidence supports neither conclusion. Only a Pass can authorize a release.

Work through four stages. Answer in the terminal, press Enter after each response and select **Check** when the stage is complete.
