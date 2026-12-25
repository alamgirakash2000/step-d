# STEP-D

**Step Therapy Embedded in Prior authorization, Part D**

Code and data of the research letter "Step Therapy Indicators and Prerequisite Drug Requirements in Medicare Part D" by Mst Ripha, MBBS, and Alamgir Hossain, MS.

## The problem

Medicare drug plans often ask a patient to try another drug first. This is step therapy. Medicare publishes a file with a step therapy indicator for every drug, but insurers can also ask for an earlier drug inside their prior authorization criteria, which are published separately. The indicator does not show these requirements.

## What we did

We joined the 2026 criteria that insurers publish, drug by drug, to the Medicare formulary file of September 16, 2026. Then we counted how many covered drugs need another drug first, by the Medicare file alone and with the criteria added.

## Main result

| Covered drug-formulary combinations that need another drug first | Medicare file alone | With the criteria (95% CI) |
| --- | --- | --- |
| As stated by the insurers | 0.7% | 12.6% (12.0 to 13.1) |
| After we verified a sample | 0.7% | 12.1% (11.3 to 12.8) |
| Only criteria that ask for more than the FDA label | 0.7% | 7.0% (6.1 to 7.9) |
| The same, cancer drugs | <0.1% | 9.0% (4.6 to 13.4) |
| The same, other drugs | 0.9% | 7.3% (6.5 to 8.8) |

This is for 43 formularies of 26 companies with 29.7 million enrollees. Every number of the letter, with the file that it comes from, is in [`letter_numbers.csv`](experiments/03_full_study/results/letter_numbers.csv).

![Drug-formulary combinations that need another drug first, by insurer](experiments/03_full_study/results/letter_figure.png)

## Folders

| Folder | Content |
| --- | --- |
| `data/` | `sources.csv` and `sources_extra.csv` list the insurer documents. `download_log.csv` holds the address, date, size and checksum of every downloaded file |
| `scripts/` | Download of all public inputs into `data/raw/`, which is not in git |
| `experiments/01_trial_100_rules/` | First trial: 100 criteria compared with FDA labels |
| `experiments/02_matching_test/` | Test on 13 formularies: can the criteria be joined to the Medicare file |
| `experiments/03_full_study/` | The study of the letter |

## The study of the letter

All in `experiments/03_full_study/`.

| Part | Where |
| --- | --- |
| Protocol with all dated changes | `PROTOCOL.md` |
| All results in words | `results/REPORT.md` |
| Reading the documents and matching the drugs | `code/step1` to `code/step4`, `code/matching_rules.py` |
| Main count, by insurer and drug group | `code/step5_results.py` |
| First check by two people, 300 criteria | `code/step6`, `code/step8`, `reading/` |
| Humana criteria, read by a language model | `code/step9_humana.py`, `reading/ai/` (instructions, texts and answers) |
| Comparison with FDA labels and other checks | `code/step10`, `code/step11`, `reading/label/`, `reading/cancer/`, `reading/weighted/` |
| Verification in the letter, 233 criteria | `code/step12_draw_second_check.py`, `code/step12_second_check.py`, `reading/second_check/` |
| Verification by drug group, unmatched codes, lists left out | `code/step14_drug_groups_and_gaps.py` |
| Figure and numbers of the letter | `code/letter_figure.py`, `code/step13_letter_numbers.py` |

`code/run_all.py` runs every step again from the saved files and compares the results with the ones from before. The environment is in `environment.yml`.

## Words used in the files

| In the files | In the letter |
| --- | --- |
| list | formulary |
| rule | prior authorization criterion |
| flag | CMS step therapy indicator |
| mark (yes or no) | the insurer statement on prerequisite therapy |
| second check | independent verification |

All data are public. There are no patient records.
