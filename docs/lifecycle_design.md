# Lifecycle design

The pipeline uses **2026-11-16** as its fixed as-of date. A lead is included in
exactly one stage and one team in each loaded snapshot.

## Stages and entry criteria

| Stage | Entry criteria | Owner |
|---|---|---|
| Service | Any high-severity ticket is Open, Pending or Escalated | Service |
| Renewal | A customer's contract ends from the as-of date through 90 days later | Renewals |
| Lapsed Customer | The most recent contract end date is before the as-of date | Win-back or Reactivation |
| Onboarding | Customer placed an order in the last 30 days | Customer Success |
| Active Customer | Has an order but is not in the renewal, lapsed or onboarding rules | Account Management |
| Opportunity | Has an open Qualification, Proposal or Negotiation opportunity | Inside Sales or Enterprise Sales |
| SQL | Qualified status or score of at least 60, without a higher-priority stage | Inside Sales or Enterprise Sales |
| MQL | Score from 30 through 59, without a higher-priority stage | Marketing Nurture |
| Dormant | No higher-priority status and lead was created more than 90 days ago | Reactivation |
| Lost | Explicit Lost status and no current customer contract | Win-back |
| Disqualified | Explicit Disqualified status and no higher-priority customer/support rule | Marketing Nurture |
| Subscriber | Remaining valid new/working prospects | Marketing Nurture |

## Routing precedence

Rules are evaluated in this order: (1) high-severity active support issue,
(2) upcoming renewal, (3) expired contract, (4) recent order/onboarding,
(5) other customer/account management, (6) open opportunity, (7) disqualified
or lost status, (8) SQL, (9) MQL, (10) dormant, then (11) subscriber.
This keeps active customer obligations ahead of prospecting activity. Within an
opportunity or SQL route, company size of at least 1,000 employees or an open
opportunity of at least $50,000 sends the record to Enterprise Sales; otherwise
Inside Sales owns it.

## Priority rules

- **High:** a high-severity active ticket; renewal due within 30 days; or an SQL
  score of at least 80. New orders in the onboarding window are also high.
- **Medium:** renewal due in 31–90 days; open opportunity with score below 60;
  SQL score below 80; MQL; recent lapsed contract; or explicit Lost status.
- **Low:** ordinary subscriber, dormant lead, disqualified lead, or a contract
  that lapsed more than 180 days ago.

The reason field contains the first applicable rule in plain language.

## Assumptions and questions for the business

1. **Renewal window is 90 days, with 30 days considered urgent.** Confirm the
   correct notice period and whether the customer success owner should also be
   notified.
2. **An active ticket is Open, Pending or Escalated; high severity takes priority
   over commercial work.** Confirm the CRM's canonical status list and whether
   only Escalated tickets should block sales outreach.
3. **1,000 employees and $50,000 opportunity value define Enterprise.** Confirm
   the segmentation thresholds, and whether country/region should affect team.
4. **A contract is considered lapsed as soon as its end date is before the
   as-of date.** Confirm any grace period and whether renewal status overrides
   a previous expired contract.
5. **The score uses the last 30 days of activities, while open opportunities add
   qualification points.** Confirm business-approved weights and whether
   activity types have different intent in practice.

These are initial transparent rules for the assignment, not a substitute for
review with sales, support and customer-success stakeholders.
