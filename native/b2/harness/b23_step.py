"""One batch of the B2.3 run, for batch.sh's STEP: collect the batch's questions (b23_questions.py), then compare each
B2.3 reader with production (b23_differential.py: value, facts, history). The library is installed once, by the first
comparison. Stops at the first failing step (exit 1).

    STEP="native/b2/harness/b23_step.py --out NAME-{n}" sh native/b2/harness/batch.sh NAME SIZE FIXTURE ...

Writes native/b2/results/questions-b23/<fixture>.json and native/b2/results/b23-NAME-N-<reader>.json."""
import subprocess
import sys

HERE = "native/b2/harness"


def main():
    args = sys.argv[1:]
    if len(args) < 3 or args[0] != "--out":
        raise SystemExit(__doc__)
    out, worlds = args[1], args[2:]
    steps = [[f"{HERE}/b23_questions.py", *worlds]]
    for i, reader in enumerate(("value", "facts", "history")):
        steps.append([f"{HERE}/b23_differential.py", "--reader", reader, "--out", f"{out}-{reader}",
                      *(["--install"] if i == 0 else []), *worlds])
    for step in steps:
        print("step:", " ".join(step[:4]), flush=True)
        if subprocess.run([sys.executable, *step]).returncode:
            raise SystemExit(f"step failed: {' '.join(step[:4])}")


if __name__ == "__main__":
    main()
