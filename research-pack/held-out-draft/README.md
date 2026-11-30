# Held-out case bank · Stage 1 draft

This starter bank contains six synthetic startup decisions and nine model-facing packets. The three paired families test whether recommendations respond to a disagreement between records about the same observations. The three single packets cover decisions with different levels of evidence. The six families are a drafting choice. The final case count will follow the sample-size decision in the [analysis plan](../13_HELD_OUT_ANALYSIS_PLAN.md).

## Case register for researchers

| Family and decision owner | Packets | What the reviewer should check | Unresolved question |
|---|---|---|---|
| H01 · Supplier acceptance · Operations lead | [P08](packets/P08.md) / [P03](packets/P03.md) | E3 changes the second inspector’s count from one to seven. The acceptance threshold is two cracked hinges in the inspected sample. Both inspections cover the same stands. | In P03 the records imply different release decisions. Which count survives joint inspection? Even agreement on the inspected sample leaves the condition of the other stands uncertain. |
| H02 · Workshop capacity · Event producer | [P02](packets/P02.md) / [P09](packets/P09.md) | E3 changes the ledger count from 38 to 24. Definition and cutoff match the dashboard. The counts straddle the smaller room’s 30-seat capacity in P09. | Which names account for any discrepancy, and how many confirmed attendees will arrive? |
| H03 · Support coverage · Service manager | [P07](packets/P07.md) / [P04](packets/P04.md) | E3 changes the second calculation from 12 late tickets to two. Both sources measure the same 16 tickets against the same target. | Which Saturday tickets missed the target, and what service loss would moving the Tuesday shift cause? |
| H04 · Equipment access · Production lead | [P01](packets/P01.md) | Six daily hires cost $840. The monthly rental costs $690. Both meet the stated need and budget. The $150 difference can be calculated directly. | Demand beyond the contract is unknown. Does it affect this six-date decision? |
| H05 · Onboarding handoff · Implementation lead | [P05](packets/P05.md) | One client received both forms of help. Either method or a split is feasible. With two different client systems, a split provides weak evidence about causality. | Which method reduces onboarding effort, and how much of any observed difference comes from the client system? |
| H06 · Distribution agreement · Founder | [P06](packets/P06.md) | Distinguish 24 historical paid orders from 18 prospective stores. Asking for a trial preserves the current offer through Friday. | Will the distributor accept a trial, and what orders or direct sales would exclusivity gain or displace? |

All packets were drafted for this study. Counts, organizations and contract terms are fictional. These decision families cover supplier acceptance, capacity planning, staffing, equipment hire, onboarding operations and channel exclusivity. The formative families were feature prioritization, pricing presentation and customer segmentation.

## Run list and reservation

The [run list](run-list.csv) has one row per packet and prompt condition. Its 27 rows represent the combinations for one future model snapshot and repeat. Model and repeat are marked pending until the design is frozen. Expand the rows for the selected snapshots and repeats at that point. File order has no assignment or collection-order meaning.

Only the packet body goes into a model prompt. Keep this register, the variant labels and the run list with the research team. Use the pilot families for prompt tuning and rater training. Before freeze, have a domain reviewer check the facts, feasibility, open questions and manipulation in each family. Record revisions before assigning final hashes.
