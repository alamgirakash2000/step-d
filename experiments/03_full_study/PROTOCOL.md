# Full study

Written on 24 December 2026, after the matching test and before the full study was started.

## What we already knew

We chose this main result, and the choice to leave out Part B or D drugs, after seeing the matching test. The numbers for the first 13 lists were also calculated before this protocol was written. So this is not a plan made before seeing the data, and every report of the study must say so.

The main result of the matching test was the share of drugs marked yes by the insurer that show no step therapy in the plan file. It was 100% on every list, because no code with prior authorization on these lists has the step therapy flag. It could not show a difference between insurers, so we replaced it.

The decision of the matching test was "between". Measure 1 was 88.8%, below the 90% needed to go on. Of the 1,485 failed codes, 1,047 were Part B or D drugs.

## Question

How many covered drugs need another drug first, and how many of them does the Medicare flag show?

## Material

- The Medicare plan file of 16 September 2026.
- The 2026 insurer documents of the matching test, and those found for the lists in `lists_to_collect.csv`. No 2027 document is used.
- `lists_to_collect.csv` ranks the drug lists by enrolled people in December 2026. The goal is to cover at least 80% of people in the plan file. Employer plans are not in that file. Lists that cannot be found are replaced by the next ones and are named in the paper.
- Only lists where the insurer prints a yes or no mark for a required earlier drug enter the main result. Humana and other lists with no mark are kept apart.
- Lists with the same drug list count once. Sanford is left out, because it has the same drug list as Arizona.
- The errors named in the report of the matching test are corrected first. The matching rules are then frozen again before any new document is read.

## Unit

One drug code (RxCUI) that is covered on one drug list, with or without prior authorization.

## Left out

Part B or D drugs, which Medicare can pay under Part B or Part D, with the same definition as in the matching test. A code with prior authorization is left out on a list in one of these cases:

- It has no rule of its own, and the document prints it in a separate Part B or D list.
- It matches a rule group for Part B or D drugs.
- It matches no rule, and the document of another insurer prints it in a Part B or D list.

With this definition a drug can be left out on one list and stay on another. As a check, we also count with these codes left out on every list.

## Main result

For each list, the share of covered drug codes that need another drug first:

1. **By the Medicare flag alone.** The plan file shows step therapy for the code.
2. **With the insurer rules added.** The plan file shows step therapy, or the code matches exactly one insurer rule and the insurer marks an earlier drug as required.

Both shares have the same denominator, all covered codes on the list after leaving out Part B or D drugs. The result is given for each list. For all lists together, the main number is the average weighted by enrolled people, with a 95% interval from resampling parent companies. The sum of the codes of all lists is given as a second number.

We take the mark that the insurer printed. We do not judge the text of the rule here. The next section checks the mark.

## Check of the insurer mark

In the first trial, 81 of 100 rules marked yes clearly asked for a different earlier drug. So the mark is not exact. A random sample of 150 rules marked yes and 150 marked no is read by two people separately, under written rules. A rule counts only if it asks for a different earlier drug. The main result is given as marked by the insurer, and again after correction with this sample.

## Insurers with no mark

For Humana and other insurers that print no mark, the rule text is read twice by separate AI readings. The same reading is first tested on 200 rules that have a mark and were checked by people. If it is right in fewer than 90% of them, these insurers are left out and shown separately. If it passes, a second version of the main result includes them.

## Other results

- Results by insurer, by drug class, by cancer or other drug, and by stand-alone drug plan or Medicare Advantage plan.
- For the drugs in a 2026 study that used the Medicare flag (Health Affairs Scholar, 10.1093/haschl/qxag290), step therapy with and without the insurer rules.
- For 300 random rules that ask for another drug, whether the FDA label asks for it too. Two separate AI readings compare the texts, and a person checks 100 of them.

## First 13 lists

Before leaving out Part B or D drugs, the flag alone gives 416 and the flag with the insurer rules gives 5,239 of 46,132 codes. If the corrected matching rules or new documents change the numbers of these lists, both numbers are shown.

`code/main_result.py` writes the result by list to `results/main_result_by_list.csv` and the check to `results/check_part_b_or_d.csv`. These numbers use the matching rules of the matching test, before any correction.

## Limits

- A code with no match, with several rules, or with a rule without a mark counts as not needing another drug, unless it has the flag. This can make the second share too low.
- Some matches are wrong. They can move the second share up or down.
- Enrollment shows how many people are in plans with a rule. It does not show how many patients met the rule.
- One drug can have several codes, so a share of codes is not a share of drugs or of patients.

## Changes

The times on 24 December 2026 were: matching rules frozen at 16:31, first new documents read at 16:33, the plan above last saved at 16:46, main count of all lists first run at 16:50. So the plan was final before the main count, but it was still edited after the first new documents were read. Any later change is listed here with its date and reason.

- 24 December 2026, before any rule was checked by a person: added that a person checks 100 of the FDA label comparisons.
- 24 December 2026, before any rule was checked by a person: the study will be published as a research letter. The comparison with FDA labels, and the check of 100 of those comparisons, are left out of the letter and are not needed to finish it. In the check of 300 rules, each person also marks whether the earlier drug is asked for in all uses of the drug or only in some uses.
- 24 December 2026, 17:08, after the main result was seen: no document could be found for 9 of the 60 lists (1,973,989 people, 4.1%). The goal of 80% is reached without them (86.4%), so we do not search further, and we name them in the paper. Humana special needs has no mark and would not enter the main count. If the other 8 lists were all as low as the lowest list (7.6%) or as high as the highest list (14.7%), the main number would be 12.3% or 12.7% instead of 12.6%.
- 24 December 2026, 17:08, before any person read a rule: the written rules for marking are saved in `reading/HOW_TO_MARK.md`. The files also hold 10 practice rules that are not among the 300. Practice is optional. Each person works in a separate file in `reading/`, without the name of the insurer. Agreement is counted before the two people talk. A rule that stays undecided counts as not asking for an earlier drug.
- 24 December 2026, 21:40, before the two people discussed any rule: Ripha and Alamgir each read all 300 rules. Their answers are saved unchanged in `reading/answers_ripha_as_given.csv` and `reading/answers_alamgir_as_given.csv`. They gave the same answer to 288 rules (96.0%, kappa 0.92). `code/step8_check_of_rules.py` counts the agreement and corrects the main number. The rules where they differ are settled by discussion.
- 24 December 2026, 21:55, after the check of 300 rules and before any AI reading: the 24 rules where the two people differed were settled by discussion (`reading/settled.csv`). The main number after correction is 12.6% (11.8 to 13.4). The AI reading of the Humana rules is fixed as follows. Two separate AI readings use the same written rules as the two people. Where the two readings differ, a third reading decides. The test uses all 300 rules checked by people, not 200, because they are now available. An answer is right when the AI and the final answer of the two people are both YES or both not YES. If fewer than 90% are right, Humana is left out. If the test is passed, a second version of the main number includes the 6 Humana lists. For these lists the share of AI answers YES, and of AI answers not YES, that people marked YES in the test corrects the count. Only codes that match exactly one Humana rule are counted, as in the main count. The other insurers without a mark stay out.
- 24 December 2026, 21:57, after the first final number (12.6%) was seen and before any AI reading: rules 55, 63 and 114 are changed from YES to NOT SURE. They only say "relapsed or refractory" and name no earlier drug, and rules 76 and 112 with the same words were already NOT SURE. This makes the number smaller: 12.4 (11.5 to 13.1). The same rule is now written in `reading/HOW_TO_MARK.md` and is given to the AI readings.
- 24 December 2026, 22:04, the AI reading is finished. `code/step9_humana.py` was written before any AI answer was compared with ours. Test: the two AI readings gave the same answer to 298 of 300 rules, and the AI was right on 296 (98.7%), so Humana is included. The AI said NO to 4 rules where our final answer is YES (84, 150, 158, 167), and never said YES where our answer was not YES. We keep our answers. If the AI were right on all four, the main number would be 12.1% (11.2 to 12.8). Humana: 278 different texts, the two readings differed on 8, and a third reading settled them. 136 texts ask for a different drug first, 117 do not and 25 are not sure. Humana alone is 12.4%. The second version of the main number, with Humana, is 12.4% (11.7 to 13.0) for 49 lists with 39,056,521 people (80.5%). The readers got the rule texts in a mixed order and the task in `reading/ai/TASK_FOR_AI_READERS.md`. They never got our answers or the insurer marks. They could also see my chat message that asked to make rules 55, 63 and 114 not sure, but those numbers did not fit their own item numbers, and they reported that they judged every rule from its text. The model was Claude Opus 5.6.
- 24 December 2026, 22:11, after the main number was seen and before any of these results: four more checks are added, because reviewers will ask these questions. The main number and its definition do not change.
  1. **FDA label.** This brings back the comparison that was dropped for the letter. It uses all 147 rules of the 300 that ask for a different drug first (final answers), cancer drugs included. The yardstick is the Indications and Usage section, with Limitations of Use, of the current FDA label of the product named in the rule. If a rule names several products, the one with the most drug codes in the study is used. The categories are those of the first trial (`experiments/01_trial_100_rules/PROTOCOL.txt`): follows the label, stricter than the label, label asks for no earlier drug, same drug, no earlier drug really asked, cannot tell. Two separate AI readings, and a third where they differ. No person checks this step. Main result: the share of rules that ask for more than the label (stricter, or label asks for none), for all, cancer and other drugs, with 95% intervals. The main number is also given with only these rules.
  2. **Strict count.** The main number with only the rules that ask for an earlier drug in all uses named in the rule (ALL in the final answers), with the same correction and interval.
  3. **People and spending.** Medicare Part D Spending by Drug, year 2024, is joined to the 43 lists by brand and generic name. For each drug I take the share of enrolled people whose list has a rule marked yes and no flag for it, and add up spending and fills with this share. Drugs that cannot be joined are counted and reported. Limits: 2024 use and 2026 rules, spending before rebates, and many fills are for people who already take the drug.
  4. **Cancer drugs by insurer.** The share of cancer drugs with a rule goes from 0% to 63% by insurer. To see if the rules really differ or only the marks, 25 cancer drugs are drawn at random (seed 20261226) from those that match one rule in all of these companies: Independence Blue Cross, Geisinger, Priority Health, HealthSun and Simply (lowest), HealthSpring, Wellcare, MCS Classicare, UnitedHealthcare (highest or largest). Two AI readings answer the same question as in the 300 rules, without the insurer and the mark, and a third where they differ.
- 24 December 2026, 22:19, the four checks are finished (`code/step10_four_more_checks.py`). FDA label: 102 of 147 rules (69.4%) ask for more than the label, 18 of 41 for cancer drugs (43.9%) and 84 of 106 for other drugs (79.2%). The two AI readings chose the same category for 137 of 147. The main number is 8.8% (7.8 to 9.7) with only these rules, 5.8% (4.8 to 6.8) with only rules for all uses, and 4.4% (3.4 to 5.3) with both conditions. The flag alone is 0.7%. Spending: drugs with an insurer rule and no flag had 14.5% of Part D spending in 2024 (41.7 of 288.7 billion dollars) and 1.3% of fills. Drugs with the flag had 0.27% and 0.12%. Cancer drugs: the difference between insurers is in the rule texts, not only in the marks. How this was done: for one rule with several strengths (Lupron Depot) all its labels were used, and 9 rules without a matched drug code were given a label by the product name. The spending file was downloaded by hand from data.cms.gov.
- 24 December 2026, 22:44, after all results above were seen, from an outside comment on the correction: the correction gave every checked rule the same weight. This is not exact, because some rules cover many more drug codes and people than others. With the same 300 answers, but each rule text weighted by the share of the main number that it carries, the main number is 12.0% (10.5 to 12.9), the count of rules that ask for more than the label 8.3% (5.7 to 10.9), all uses 2.9% (1.6 to 4.8), and both 2.3% (1.3 to 3.9). The earlier 5.8% and 4.4% were too high, because rules for many products more often ask for an earlier drug only in some uses. The weights leave few effective rules (about 20 of 150), so the intervals are wide. To get firm numbers, and before any of these answers are seen, the plan is: AI reads the 216 rule texts marked yes that carry 70% of the weight of all texts marked yes, each beside the FDA label of its product, and the 107 texts marked no that carry 50% of the weight of all texts marked no. The questions are the same as in the 300 rules and in the label comparison. One reading is used, because two readings agreed on 298 of 300 rules. Where people have read the text, the answer of the people counts. The part of the weight that is not read is estimated from the random sample of 150 texts, weighted. This weighted correction replaces the first one for all numbers, whatever it gives.
- 24 December 2026, 22:51, the weighted correction is finished (`code/step11_final_numbers.py`, `results/final_numbers.csv`). These are the final numbers, and they replace all earlier corrected numbers. Main number: 12.0% (11.4 to 12.5), 11.3 points above the flag (10.4 to 12.0). With Humana: 12.0% (11.5 to 12.4). Rules that ask for more than the FDA label: 7.4% (6.5 to 9.7). Rules for all uses: 4.2% (3.0 to 5.4). Both conditions: 3.1% (2.1 to 4.5). Cancer drugs: 44.5% (28.4 to 52.8). Other drugs: 8.5% (7.8 to 10.4). Texts read by people or AI carry 62% of the weight. Five of the 216 texts were read again, because the first label beside them was for another strength or product (Lupron Depot, tadalafil for pulmonary hypertension, Zoryve cream).
- 24 December 2026, 22:51, adalimumab: the 561 entries in the 43 lists come from 31 different rule texts. AI read the part on rheumatoid arthritis in all 31. Each asks a new patient to try another drug first, or to be unable to take it. The FDA label of Humira asks for no earlier drug for rheumatoid arthritis. The flag marks none of the 561 entries.
- 24 December 2026, 22:51, spending: 41.7 billion dollars assumes that the plans outside the 43 lists are similar. If they had no such rule at all, it would be 25.5 billion dollars (8.8%).
- 24 December 2026, 22:57, after all results above were seen and before the sample below was drawn: a second check by people is added, so that the main number and the strict numbers of the 43 lists rest on people and not on AI.
  - **What is drawn.** Entries of the 43 lists: one covered drug code in one list that matches exactly one rule and has no flag. An entry is drawn in proportion to the enrolled people of the list divided by the covered codes of the list, which is the weight that it has in the main number. 200 entries come from rules marked yes and 60 from rules marked no (systematic draw, seed 20261227). The same rule and drug drawn twice is read once and counts twice.
  - **Who reads.** Ripha and I, each alone, without the insurer, the mark or any AI answer. We talk only after both are finished.
  - **Questions.** (1) Must the patient use a different drug first? YES, NO or NOT SURE, with the rules of `reading/HOW_TO_MARK.md`. If YES: (2) in all uses named in the rule, or only in some? (3) Does the rule ask for more than the FDA label of this drug? MORE, when for at least one use on the label the rule asks for an earlier drug and the label does not, or asks for more or other earlier drugs than the label. SAME, when the label already limits the drug to patients with this earlier treatment, or when the earlier drug is asked only for a use that is not on the label. NOT SURE otherwise.
  - **Count.** Agreement and kappa are counted on the answers as given. Differences are settled by talking. NOT SURE counts as NO in question 1 and as SAME in question 3.
  - **Numbers.** Share = flag + (weight of all entries marked yes) x (part of the 200 with YES) + (weight of all entries marked no) x (part of the 60 with YES). The same with ALL, with MORE, and with ALL and MORE. The 95% interval draws the parent companies again and the two samples again. These numbers replace the ones of `code/step11_final_numbers.py`, whatever they are. The AI answers are then compared with the answers of the people, and reported as such.
- 24 December 2026, 23:04, before anyone has answered: the two files for the second check are ready (`reading/second_check/rules_second_check_alamgir.xlsx` and `rules_second_check_ripha.xlsx`). The draw gave 233 different pairs of rule and drug. Both files show the same rules in the same order, with no insurer name, no mark and no AI answer. Words such as "tried" and "failed" are printed in blue to help find the place. Beside each rule stands the section on approved uses of the current FDA label of the drug (openFDA, `reading/second_check/fda_labels.json`). Labels of sildenafil and metformin were changed by hand to the right product (Revatio for the 20 mg tablet, metformin extended release). For generic drugs, the newest label of the same drug and route is used.
- The numbers for cancer drugs and other drugs apart stay those of `code/step11_final_numbers.py`, because the new sample is too small to split.
- 25 December 2026, 00:05, both lists of answers are in, and the key with the marks is still closed. They are saved as given (`reading/second_check/answers_ripha_as_given.csv`, `answers_alamgir_as_given.csv`). Agreement as given: question 1 with three answers 223 of 233 (95.7%, kappa 0.90). All questions together 211 of 233 (90.6%, kappa 0.88). Where both said YES (161 rules): all or some uses 155 (96.3%, kappa 0.91), more than the label or not 153 (95.0%, kappa 0.90). 22 rules differ and are settled by talking.
- Mistake found while the differences were listed: rule 122 (methadone 10 mg tablet) showed the label of the methadone liquid for addiction, which has no pain use. The label of the tablet is used when this rule is settled (openFDA set id 540edd43-165d-4257-b989-3bccc8f54afb). The other labels of generic drugs were looked through again and no second case was found. The labels as shown to the readers are kept in `fda_labels_as_shown_to_the_readers.json`.
- 25 December 2026, 00:16, second check finished. The 22 differences are settled (`reading/second_check/settled_answers.csv`), then the key was opened and `code/step12_second_check.py` was run. People said YES for 188 of the 200 entries marked yes and for 1 of the 60 marked no. Shares: different drug first 12.1% (11.3 to 12.8), more than the FDA label 6.9% (6.0 to 7.7), all uses 3.6% (2.8 to 4.3), both 2.6% (1.9 to 3.2). They replace the all-drug numbers of step 11 (12.0, 7.4, 4.2 and 3.1). A second calculation written apart gave the same shares.
- AI against people, on the 137 rules whose text AI had read before and people had not: different drug first 137 of 137 the same, more than the label 134, all uses 132.
- Two settled answers are open for a second look: rules 84 and 122 have the same text and a like label, but were settled as SM and SS. Rule 91 asks for an earlier drug in a use on the label, and was settled as SAME. Changing them moves only the share beyond the label, from 6.9% to at most 7.0%.
- 25 December 2026, 00:19, after the numbers were seen: rules 122 and 91 are changed to SM, so that the same text gets the same answer (84 and 122) and rule 91 follows the marking sheet. Only the share beyond the label moves, from 6.9% (6.0 to 7.7) to 7.0% (6.1 to 7.9). The answers of AI and people are then the same for 133 of 137 on this question.
- 25 December 2026, 00:43, writing of the letter: the spending estimate is left out of the letter, because it depends on the assumption that the plans outside the 43 lists are similar. It stays in `results/REPORT.md`. No other number changes.
- 25 December 2026, 00:52, the folder is put in order for publication. New scripts: `code/step12_draw_second_check.py` draws the sample of the second check again and gives the same 233 rules, and `code/step13_letter_numbers.py` writes every number of the letter into one table. The agreement counts are now part of `code/step12_second_check.py`. The notes of the document search moved to `results/document_search/`. No result changed.
- 25 December 2026, 01:43, after all results above were seen, from an outside comment on the letter: `code/step14_drug_groups_and_gaps.py` adds four details. No earlier number changes.
  - **Cancer drugs and other drugs in the second check.** The protocol kept the numbers of step 11 for the two groups, because the sample was expected to be too small to split. It has 113 entries for cancer drugs and 147 for other drugs, so the split is now made, and it is reported as post hoc. Share with the flag or a rule that asks for more than the FDA label: cancer drugs 9.0% (4.6 to 13.4), other drugs 7.3% (6.5 to 8.8). Any different drug first: 47.1% (30.7 to 55.7) and 8.3% (7.6 to 10.0). The numbers of step 11 for more than the label, 12.2% (6.3 to 22.4) and 7.1% (5.9 to 9.0), stay in `results/final_numbers.csv`.
  - **Codes that match no single rule.** 745 of 38,127 codes with prior authorization in the 43 lists (2.0%). If all of them asked for a different drug first, the main number would be 12.8% and not 12.6%.
  - **Lists that are not in the main count.** The Medicare flag is on 0.7% of the codes in the 43 lists, 0.8% in the Humana lists, less than 0.1% in the 9 other lists without a mark and 0.4% in the 9 lists without a document. Prior authorization: 27%, 27%, 17% and 30%.
  - **Entries drawn twice.** When they are drawn again as one unit, no limit of an interval moves by more than 0.2 points.
- The title of the letter is now "Step Therapy Indicators and Prerequisite Drug Requirements in Medicare Part D", because many rules for cancer drugs only follow the FDA label.
- 25 December 2026, 14:20, writing of the letter: JAMA allows only extra methods in the supplement of a research letter, no extra results. The results that were in the supplement are now in the letter or only in this repository (`results/gaps_and_mistakes.csv`, `results/second_check_by_drug_group.csv`, `results/final_numbers.csv`). No number changes.
