# Summary: distance since the last service predicts a breakdown best (cars that broke down averaged 11,700 km since service, the rest 7,300), then how hard a car is worked (km per day and load factor).
# Total mileage and age predict nothing: both groups average about 53,000 km and 5.9 years, so "older, higher-mileage cars break down" is not what this data says.

"""Breakdown-risk analysis for KM-Waechter.

The 80% rule only speaks up once a car has used most of its service window. This script reads
fleet_history.csv (120 cars, and we know which ones later broke down), finds which columns
actually separate the cars that broke down from those that did not, builds a 0-100 risk score
from those columns only, and ranks the cars by it.

Run:  python analyze.py          (top 10)
      python analyze.py --all    (every car)
"""

import sys
from pathlib import Path

import pandas as pd

from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT

HISTORY_FILE = Path(__file__).with_name("fleet_history.csv")
FACTORS = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]
RULE_KM = SERVICE_INTERVAL_KM * WARN_AT_PERCENT / 100   # 12,000 km: where the 80% rule fires

# A column "separates" the groups if it beats a coin flip by at least 10 points (see separation()).
SEPARATES_BY = 0.10
# Two trusted columns that move together this closely measure the same thing; they are merged
# into one signal so the score does not count it twice.
SAME_SIGNAL_CORR = 0.8


def separation(values: pd.Series, broke: pd.Series) -> float:
    """Return the chance that a car that broke down has a higher value than one that did not.

    0.5 means the column tells the groups apart no better than a coin flip. 1.0 means every car
    that broke down is higher than every car that did not; 0.0 means every one is lower. Ties
    count half.
    """
    ranks = values.rank()
    n_broke = int(broke.sum())
    n_ok = len(broke) - n_broke
    return float((ranks[broke == 1].sum() - n_broke * (n_broke + 1) / 2) / (n_broke * n_ok))


def compare_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Compare the cars that broke down with the rest, one column at a time."""
    broke = df["broke_down"]
    table = pd.DataFrame({
        "mean, no breakdown": df.loc[broke == 0, FACTORS].mean(),
        "mean, broke down": df.loc[broke == 1, FACTORS].mean(),
        "separation": [separation(df[col], broke) for col in FACTORS],
    })
    table["separates?"] = (table["separation"] - 0.5).abs() >= SEPARATES_BY
    return table


def breakdown_rate_by_quarter(df: pd.DataFrame) -> pd.DataFrame:
    """Percent of cars that broke down, in each quarter of the fleet sorted by a column."""
    labels = ["lowest 25%", "2nd", "3rd", "highest 25%"]
    return pd.DataFrame({
        col: df.groupby(pd.qcut(df[col], 4, labels=labels), observed=True)["broke_down"].mean() * 100
        for col in FACTORS
    }).T.round(0).astype(int)


def group_same_signal(df: pd.DataFrame, cols: list[str]) -> list[list[str]]:
    """Group columns that are strongly correlated, so each real signal is counted once."""
    groups: list[list[str]] = []
    for col in cols:
        home = next(
            (g for g in groups if any(abs(df[col].corr(df[other])) >= SAME_SIGNAL_CORR for other in g)),
            None,
        )
        if home is None:
            groups.append([col])
        else:
            home.append(col)
    return groups


def risk_scores(df: pd.DataFrame, groups: list[list[str]]) -> pd.Series:
    """Return a 0-100 breakdown-risk score per car.

    Each column becomes a percentile within the fleet (0 = lowest, 1 = highest; flipped if a
    LOW value is the risky one). Columns in the same group are averaged into one signal. Each
    signal then counts in proportion to how far it beats a coin flip at separating the groups.
    """
    broke = df["broke_down"]
    signals, weights = [], []
    for group in groups:
        parts = []
        for col in group:
            pct = df[col].rank(pct=True)
            parts.append(pct if separation(df[col], broke) >= 0.5 else 1 - pct)
        signal = sum(parts) / len(parts)
        signals.append(signal)
        weights.append(separation(signal, broke) - 0.5)
    return 100 * sum(w * s for w, s in zip(weights, signals)) / sum(weights)


def main() -> None:
    pd.set_option("display.width", 120)
    df = pd.read_csv(HISTORY_FILE)
    n_broke = int(df["broke_down"].sum())
    print(f"Step 1 - {len(df)} cars, {n_broke} of them later broke down.\n")

    table = compare_groups(df)
    print("Each column, cars that broke down vs the rest")
    print("(separation: 0.50 = coin flip, 1.00 = perfect)")
    print(table.round(2).to_string(), "\n")
    print("Percent of cars that broke down, by quarter of the fleet for each column")
    print("(a column that matters is much higher on the right than on the left)")
    print(breakdown_rate_by_quarter(df).to_string(), "\n")

    trusted = table.index[table["separates?"]].tolist()
    ignored = table.index[~table["separates?"]].tolist()
    print(f"Trusted: {', '.join(trusted)}. The groups differ clearly on these, and the")
    print("  top quarter of the fleet breaks down far more often than the bottom quarter.")
    print(f"Not used: {', '.join(ignored)}. Both groups have almost the same average, and the")
    print("  top quarter breaks down no more often than the bottom quarter. They look like the")
    print("  obvious answer, but the data says they are a coin flip.\n")

    groups = group_same_signal(df, trusted)
    print("Step 2 - risk score from the trusted columns only")
    for group in groups:
        if len(group) > 1:
            corr = df[group].corr().iloc[0, 1]
            print(f"  {' and '.join(group)} move together (correlation {corr:.2f}): they both")
            print("  measure how hard the car is worked, so they are merged into one signal.")
    df["risk"] = risk_scores(df, groups).round(1)
    df["80% rule flags it"] = df["km_since_service"] >= RULE_KM
    ranked = df.sort_values("risk", ascending=False)
    print(f"  Score separation: {separation(df['risk'], df['broke_down']):.2f} "
          f"(best single column: {table['separation'].max():.2f})\n")

    shown = ranked if "--all" in sys.argv else ranked.head(10)
    print(f"Step 3 - cars ranked by risk, highest first ({'all' if len(shown) == len(df) else 'top 10'})")
    columns = ["car_id", "risk", "km_since_service", "avg_daily_km", "load_factor",
               "80% rule flags it", "broke_down"]
    print(shown[columns].to_string(index=False), "\n")

    rule_count = int(df["80% rule flags it"].sum())
    rule_hits = int(df.loc[df["80% rule flags it"], "broke_down"].sum())
    top = ranked.head(rule_count)
    early = top[~top["80% rule flags it"]]
    print("Step 4 - does it beat the 80% rule?")
    print(f"  The 80% rule flags {rule_count} cars; {rule_hits} of them broke down.")
    print(f"  The {rule_count} highest-risk cars include {int(top['broke_down'].sum())} that broke down.")
    print(f"  {len(early)} of those {rule_count} are cars the 80% rule has not flagged yet: "
          f"{', '.join(early['car_id'])}")
    print(f"  {int(early['broke_down'].sum())} of those {len(early)} did later break down, "
          f"below {RULE_KM:,.0f} km since service, where the rule was still silent.")
    print("  Caveat: this is measured on the same 120 cars the score was built from, which")
    print(f"  flatters it, and {n_broke} breakdowns is a small sample. Use the score to decide")
    print("  which cars to inspect first, not as a promise of which ones will fail.")


if __name__ == "__main__":
    main()
