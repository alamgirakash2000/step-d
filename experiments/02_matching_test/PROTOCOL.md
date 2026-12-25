# Matching test

Written on 24 December 2026, before any document was matched with the plan file, apart from a look at the Blue Cross Blue Shield of Michigan and Aetna lists in the first trial.

## Question

Can the insurers' prior authorization documents be joined reliably, drug by drug, to Medicare's public plan file?

## Material

- The 2026 documents in `data/sources.csv`, one for each insurer.
- A document enters the test if it is for 2026, is not for an employer plan, and can be tied to one drug list in the plan file. The tie is the formulary ID printed in the document, or the plan name and contract when no ID is printed.
- The plan file of the month closest to the date of the document.

## Unit

One drug code (RxCUI) that has prior authorization on one drug list.

## Matching

Drug name first (brand or generic), then dose form, then strength when the document prints it. The matching rules are written on three lists only: Blue Cross Blue Shield of Michigan, Aetna and HealthSpring. They are then frozen and used on all other lists.

## Measures

1. Share of drug codes with prior authorization that match exactly one insurer rule.
2. Share of products in the insurer document that match at least one drug code.
3. Share of correct matches in 100 random matches checked by hand, from the lists not used to write the matching rules.

## Decision

| Result on the lists not used to write the rules | Decision |
| --- | --- |
| Measure 1 is 90% or more, measure 3 is 95% or more, and at least 10 lists can be used | Go on to the full study |
| Measure 1 is below 75%, or measure 3 is below 90% | Stop, the main result cannot be trusted |
| Anything between | Find the cause and report it before going on |

## First look at the main result

For matched drug codes: the share where the insurer marks an earlier drug as required and the plan file shows no step therapy. It is reported for each list, and separately for cancer drugs and other drugs. It does not affect the decision above.
