import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from password_auditor import analyze_password, load_words, rate_password

FOLDER = Path(__file__).resolve().parent
DATASET = FOLDER.parent / "passwords_dataset.csv"
LIMIT = None  # Set to 100 if you want a quick trial run.


def main():
    common_passwords = load_words("common_passwords.txt")
    dictionary_words = load_words("dictionary_words.txt")
    ratings = []
    issues = []
    skipped = 0

    # Run each CSV sample through the same checks the menu uses.
    with DATASET.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row_number, row in enumerate(reader, start=1):
            if LIMIT is not None and row_number > LIMIT:
                break

            password = row["Password"]
            if not password or password.isspace() or len(password) > 256:
                skipped += 1
                continue

            result = analyze_password(password, common_passwords, dictionary_words)
            ratings.append(rate_password(result))

            checks = result["checks"]
            issues.append([
                not checks["At least 12 characters"],
                not checks["Uppercase letter"],
                not checks["Lowercase letter"],
                not checks["Number"],
                not checks["Symbol"],
                bool(result["dictionary_words"]),
                result["common"] or result["decorated_common"],
                result["repeated"],
                result["sequence"],
            ])

    if not ratings:
        print("No valid samples were found.")
        return

    ratings = np.array(ratings)
    issues = np.array(issues, dtype=bool)

    # Graph 1: Count how many samples got each rating.
    groups = ["Weak", "Moderate", "Strong"]
    counts = [np.count_nonzero(ratings == group) for group in groups]

    print(f"Analyzed {len(ratings):,} samples. Skipped {skipped:,}.")
    for group, count in zip(groups, counts):
        print(f"{group}: {count:,} ({count / len(ratings):.1%})")

    fig, ax = plt.subplots()
    bars = ax.bar(groups, counts, color=["#d66b55", "#e2af4a", "#398b82"])
    ax.bar_label(bars, labels=[f"{count:,}" for count in counts])
    ax.margins(y=0.15)
    ax.set(title="Password ratings from our auditor", ylabel="Number of samples")
    fig.savefig(FOLDER / "rating_counts.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Graph 2: Compare how often each issue appears within each rating group.
    # These labels follow the same order as the values in issues.append().
    issue_names = [
        "Too short",
        "No uppercase",
        "No lowercase",
        "No number",
        "No symbol",
        "Listed word",
        "Common match",
        "Repeats",
        "Sequence",
    ]
    positions = np.arange(len(issue_names))
    fig, ax = plt.subplots(figsize=(13, 5))

    for group, offset in [("Weak", -0.18), ("Moderate", 0.18)]:
        group_issues = issues[ratings == group]
        if len(group_issues) == 0:
            continue

        percentages = group_issues.mean(axis=0) * 100
        ax.bar(
            positions + offset,
            percentages,
            width=0.36,
            label=f"{group} (n={len(group_issues):,})",
        )

    ax.set_xticks(positions, issue_names)
    ax.set(
        title="Common issues in Weak and Moderate samples",
        ylabel="Percent within rating group",
        ylim=(0, 105),
    )
    if ax.containers:
        ax.legend()

    fig.savefig(FOLDER / "issues_by_rating.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    print("Saved rating_counts.png and issues_by_rating.png.")


if __name__ == "__main__":
    main()