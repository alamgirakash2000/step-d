"""Run steps 2 to 5 and the report again from the saved downloads and compare every results file with the one from before."""
import hashlib, subprocess, sys
from pathlib import Path
from common import RESULTS

STEPS = ["step2_read_documents.py", "step3_drug_lists.py", "step4_match.py", "step5_results.py", "own_check.py", "write_report.py"]


def state():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [*RESULTS.glob("*.csv"), *RESULTS.glob("*.md")]}


def main():
    before = state()
    for step in STEPS:
        print("==", step, flush=True)
        subprocess.run([sys.executable, str(Path(__file__).with_name(step))], check=True)
    after = state()
    changed = [n for n in after if n in before and before[n] != after[n]]
    new = [n for n in after if n not in before]
    print(f"\n{len(after)} results files, {len(after) - len(changed) - len(new)} the same as before, changed: {changed}, new: {new}")


if __name__ == "__main__":
    main()
