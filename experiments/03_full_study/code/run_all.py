"""Run every step of the full study again from the saved files and compare each results file with the one from before.

Steps in the same group do not need each other and run at the same time.
"""
import hashlib, subprocess, sys
from pathlib import Path
from common import RESULTS

GROUPS = [["step1_check_documents.py", "step2_read_documents.py", "main_result.py"], ["step3_drug_lists.py"], ["step4_match.py"],
          ["step1_test_ties.py", "step5_results.py", "step6_rules_to_check.py", "step7_missing_lists.py"], ["step8_check_of_rules.py", "step9_humana.py"], ["step10_four_more_checks.py", "step11_final_numbers.py"],
          ["step12_draw_second_check.py", "step12_second_check.py", "step14_drug_groups_and_gaps.py", "letter_figure.py"], ["step13_letter_numbers.py", "write_report.py"]]


def state():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [*RESULTS.glob("*.csv"), *RESULTS.glob("*.md"), *RESULTS.glob("*.txt")]}


def main():
    before = state()
    for group in GROUPS:
        print("==", ", ".join(group), flush=True)
        running = [subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name(step))]) for step in group]
        failed = [step for step, p in zip(group, running) if p.wait() != 0]
        if failed:
            raise SystemExit(f"stopped, failed: {failed}")
    after = state()
    changed = [n for n in after if n in before and before[n] != after[n]]
    new = [n for n in after if n not in before]
    print(f"\n{len(after)} results files, {len(after) - len(changed) - len(new)} the same as before, changed: {changed}, new: {new}")


if __name__ == "__main__":
    main()
