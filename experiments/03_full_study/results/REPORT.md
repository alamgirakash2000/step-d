# Full study: report

**The Medicare flag says that 0.7% of covered drug codes need another drug first. With the insurer rules added it is 12.6%.** I chose this result after seeing the matching test, and the numbers of the first 13 lists were known before the protocol was written.

**People covered.** 59 lists with a 2026 document cover 41,919,314 of 48,520,547 people (86.4%). The main count uses 43 of them, with 29,654,266 people (61.1%).

Shares in %, average weighted by people, with the 95% interval from resampling 26 parent companies. Part B or D drugs are left out.

| | Flag alone | With insurer rules | Second number: sum of all codes |
| --- | --- | --- | --- |
| All 43 lists | 0.7 | **12.6** (12.0 to 13.1) | 0.8 and 12.0 (1,178 and 17,407 of 145,359) |
| Cancer drugs | 0.0 | **48.4** (30.2 to 56.8) | 0.0 and 35.1 (4 and 5,307 of 15,137) |
| Other drugs | 0.9 | **8.8** (8.1 to 10.5) | 0.9 and 9.8 (1,166 and 12,092 of 123,811) |
| Stand-alone plans (9 lists) | 0.6 | **13.0** (12.2 to 13.3) | 0.7 and 12.9 (190 and 3,775 of 29,159) |
| Medicare Advantage (33 lists) | 0.8 | **12.1** (11.4 to 12.6) | 0.8 and 11.7 (929 and 13,191 of 113,195) |
| Both kinds of plan (Michigan, 1 list) | 2.0 | **14.7** | 2.0 and 14.7 (59 and 441 of 3,005) |

| Insurer | Lists | People | Flag alone | With insurer rules |
| --- | --- | --- | --- | --- |
| Wellcare | 6 | 9,972,811 | 0.5 | 13.2 |
| UnitedHealthcare | 4 | 9,638,877 | 1.1 | 12.2 |
| Aetna, SilverScript | 3 | 4,461,860 | 0.1 | 12.1 |
| HealthSpring | 3 | 2,128,286 | 0.9 | 13.3 |
| Devoted Health | 3 | 477,783 | 1.1 | 13.7 |
| MMM, HealthSun and Simply, Optimum and Freedom | 3 | 348,567 | 0.4 | 8.9 |
| MCS Classicare | 1 | 325,026 | 0.7 | 14.7 |
| Priority Health | 1 | 257,838 | 0.8 | 9.1 |
| Excellus BlueCross BlueShield | 1 | 235,714 | 0.5 | 8.5 |
| Healthfirst | 1 | 225,667 | 0.7 | 13.7 |
| 16 other companies | 17 | 1,581,837 | 1.0 | 12.2 |

- By list, the second share goes from 7.6% to 14.7%. All lists and companies are in `main_count_by_list.csv` and `main_count_by_group.csv`.
- Cancer drugs differ most, from 0.0% (Independence Blue Cross) to 63.0% (HealthSpring). This is what the insurers print.
- The two largest companies hold 66% of the people. The stand-alone lists come from only 5 companies.
- First 13 lists with Part B or D drugs: 416 and 5,239 of 46,132, as expected. With the corrected matching rules: 416 and 5,249.

**Lists with no mark, kept apart.** 15 lists with 12,251,542 people (25.3%). Humana has 6 of them (9,402,255 people). The others are Kaiser Permanente, SCAN, Alignment Health, Blue Cross NC, Blue Cross Minnesota, Blue Cross Blue Shield of Kansas, Blue Cross Blue Shield of Alabama, Community First Health Plans.

**Matched to one rule.** Below 90% are only the 6 Humana lists (26408, 26400, 26399, 26411, 26402, 26412), with 82.9% to 83.9%, because Humana prints one rule for each dose form. The other new lists have 90.3% to 99.9% (`match_by_list.csv`).

**No document.** 9 of the 60 lists: Anthem 26036 (763,982), Highmark 26018 (242,965), Humana special needs 26409 (218,154), Anthem 26037 (178,640), Network Health 26128 (128,055), UPMC HMO Rx 26307 (124,785), Medica 26420 (124,769), Florida Blue 26250 (98,004), Blue Cross MedicareRx Value 26263 (94,635).

**What went wrong or was decided**

- `PROTOCOL.md` first said that it was completed before any new document was read. This was not exact and is now corrected. The file was last saved at 16:46 on 24 December, my code read the first new documents at 16:33, and the main count of all lists first ran at 16:50. The matching rules were frozen at 16:31.
- Every document fits its own list best, or within 0.6 points of the best. Florida Blue and Medica have a file, but the plan was not certain, so it is not used.
- Geisinger prints only YES or N/A. N/A counts as not needing another drug.
- For Anthem and Humana some file names were guessed, and one request went to a data address of the Anthem shop page. All failed.
- Claude read 45 random new matches and all looked right. No person has checked them.

**Check of 300 rules by two people**

300 rules, half marked yes and half marked no by the insurer. Ripha and I gave the same answer to 288 (96.0%, kappa 0.92). After we settled the differences, 139 of the 150 rules marked yes and 8 of the 150 rules marked no really ask for a different drug first. The numbers of step 11 below use these answers.

**Humana, read by AI**

Humana prints no mark, so AI read its 278 different rule texts twice, and a third reading settled the differences. In the test on our 300 rules the AI was right on 296 (98.7%). Humana alone: flag 0.85%, with its rules 12.2%. About 17% of the Humana codes with prior authorization do not match exactly one rule. They count as not asking, so the Humana number can be a little too low.

**Four more checks, planned before their results were seen** (`four_more_checks.csv`)

| Question | Result |
| --- | --- |
| Do the rules only follow the FDA label? | No. 102 of 147, 69.4% (61.5 to 76.3) of the rules ask for more than the label. Cancer drugs: 18 of 41, 43.9% (29.9 to 59.0). Other drugs: 84 of 106, 79.2% (70.6 to 85.9) |
| Medicare Part D spending in 2024 on drugs with an insurer rule and no flag | 14.5%, 41.7 billion dollars. With the flag: 0.27%, 0.8 billion dollars |
| Fills in 2024 for drugs with an insurer rule and no flag | 1.3%, 22.7 million fills. With the flag: 0.12%, 2.0 million fills |

- The label comparison was read by AI only: two readings with the same category for 137 of 147 rules, and a third reading for the others.
- Spending is before rebates, joins 2024 use with 2026 rules, and includes fills of people who already take the drug. So it shows which drugs have such rules, not how much was blocked.
- The large difference between insurers for cancer drugs is real. For 25 random cancer drugs, the rule texts ask for an earlier drug in 0 to 4 cases at the four lowest insurers, and in 10 to 12 cases at the four highest or largest (`cancer_rules_by_insurer.csv`). The lowest insurers mostly ask only for the diagnosis.

**Second check by people** (`second_check_numbers.csv`, `code/step12_second_check.py`)

Ripha and I read 233 rules drawn in proportion to people, each alone and without seeing the insurer or its mark. These numbers are the ones for all drugs in the letter.

| Only rules that | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- |
| ask for a different drug first | **12.1** (11.3 to 12.8) | 11.4 (10.4 to 12.1) |
| ask for more than the FDA label | **7.0** (6.1 to 7.9) | 6.3 (5.4 to 7.2) |
| cover all uses named in the rule | **3.6** (2.8 to 4.3) | 2.8 (2.1 to 3.6) |
| cover all uses and ask for more than the label | **2.6** (1.9 to 3.2) | 1.8 (1.3 to 2.5) |

- Agreement: different drug first 95.7% (kappa 0.90), all uses 96.3% (kappa 0.91), more than the label 95.0% (kappa 0.90).
- The mark of the insurer was right for 188 of 200 entries marked yes and for 59 of 60 marked no.
- AI against people, on 137 rules that people had not read before: 137, 133 and 132 the same for different drug first, more than the label and all uses.

**Second check by drug group, added after all results were seen** (`second_check_by_drug_group.csv`, `gaps_and_mistakes.csv`, `code/step14_drug_groups_and_gaps.py`)

| Drugs | Only rules that | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- | --- |
| cancer drugs | ask for a different drug first | **47.1** (30.7 to 55.7) | 47.1 (30.6 to 55.7) |
| cancer drugs | ask for more than the FDA label | **9.0** (4.6 to 13.4) | 9.0 (4.5 to 13.4) |
| cancer drugs | cover all uses named in the rule | **8.1** (3.9 to 12.3) | 8.1 (3.9 to 12.3) |
| cancer drugs | cover all uses and ask for more than the label | **2.1** (0.4 to 4.5) | 2.1 (0.4 to 4.5) |
| other drugs | ask for a different drug first | **8.3** (7.6 to 10.0) | 7.5 (6.8 to 9.4) |
| other drugs | ask for more than the FDA label | **7.3** (6.5 to 8.8) | 6.5 (5.7 to 8.2) |
| other drugs | cover all uses named in the rule | **3.2** (2.5 to 4.1) | 2.4 (1.7 to 3.3) |
| other drugs | cover all uses and ask for more than the label | **2.8** (2.1 to 3.6) | 2.0 (1.3 to 2.8) |

Most rules for cancer drugs do not ask for more than the FDA label. Most rules for other drugs do.

**Numbers of step 11** (`final_numbers.csv`, `code/step11_final_numbers.py`)

For all drugs these are replaced by the second check above. For cancer drugs and other drugs apart they were the planned numbers. The letter gives the ones of the second check by people. Every rule text is weighted by the drug codes and people that it covers. Texts read by people or AI carry 61.8% of the weight. The rest is estimated from the random sample of 300 texts. This replaces the first correction, which gave every rule the same weight.

| Drugs and lists | Only rules that | Flag alone | With insurer rules (95% interval) | Difference in points |
| --- | --- | --- | --- | --- |
| all drugs, 43 lists | ask for a different drug first | 0.73 | **12.0** (11.4 to 12.5) | 11.3 (10.4 to 12.0) |
| all drugs, 43 lists | ask for more than the FDA label | 0.73 | **7.4** (6.5 to 9.7) | 6.7 (5.8 to 9.1) |
| all drugs, 43 lists | cover all uses of the drug | 0.73 | **4.2** (3.0 to 5.4) | 3.4 (2.4 to 4.5) |
| all drugs, 43 lists | cover all uses and ask for more than the label | 0.73 | **3.1** (2.1 to 4.5) | 2.4 (1.5 to 3.7) |
| all drugs, 43 lists and Humana | ask for a different drug first | 0.76 | **12.0** (11.5 to 12.4) | 11.3 (10.6 to 11.9) |
| all drugs, 43 lists and Humana | cover all uses of the drug | 0.76 | **4.8** (3.2 to 6.0) | 4.0 (2.7 to 5.2) |
| other drugs, 43 lists | ask for a different drug first | 0.85 | **8.5** (7.8 to 10.4) | 7.7 (7.0 to 9.9) |
| other drugs, 43 lists | ask for more than the FDA label | 0.85 | **7.1** (5.9 to 9.0) | 6.2 (5.2 to 8.4) |
| other drugs, 43 lists | cover all uses of the drug | 0.85 | **3.3** (2.1 to 4.6) | 2.5 (1.5 to 3.6) |
| other drugs, 43 lists | cover all uses and ask for more than the label | 0.85 | **3.0** (1.8 to 4.5) | 2.2 (1.1 to 3.4) |
| other drugs, 43 lists and Humana | ask for a different drug first | 0.89 | **8.5** (7.9 to 9.9) | 7.6 (7.0 to 9.2) |
| other drugs, 43 lists and Humana | cover all uses of the drug | 0.89 | **3.9** (2.3 to 5.2) | 3.0 (1.6 to 4.2) |
| cancer drugs, 43 lists | ask for a different drug first | 0.0 | **44.5** (28.4 to 52.8) | 44.5 (28.4 to 52.8) |
| cancer drugs, 43 lists | ask for more than the FDA label | 0.0 | **12.2** (6.3 to 22.4) | 12.2 (6.3 to 22.4) |
| cancer drugs, 43 lists | cover all uses of the drug | 0.0 | **13.1** (6.3 to 18.3) | 13.1 (6.2 to 18.3) |
| cancer drugs, 43 lists | cover all uses and ask for more than the label | 0.0 | **5.0** (0.7 to 12.2) | 5.0 (0.7 to 12.2) |
| cancer drugs, 43 lists and Humana | ask for a different drug first | 0.0 | **44.9** (34.2 to 51.4) | 44.9 (34.2 to 51.4) |
| cancer drugs, 43 lists and Humana | cover all uses of the drug | 0.0 | **13.8** (8.6 to 17.6) | 13.8 (8.6 to 17.6) |

The 9 missing documents are not needed (see Changes in `PROTOCOL.md`).
