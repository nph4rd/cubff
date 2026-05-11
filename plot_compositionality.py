#!/usr/bin/env python3
"""Plot compositionality trajectories from a CSV produced by
`bin/main --log_compositionality ...`.

The CSV columns:
  interaction_number,
  K_childA, K_childA_given_A, K_childA_given_B, K_childA_given_AB,
  K_childB, K_childB_given_A, K_childB_given_B, K_childB_given_AB

`K_childX` is the zlib-compressed size of child X alone (a proxy for K(X)).
`K_childX_given_Y` is compress(parent_Y || child_X) - compress(parent_Y),
a proxy for the conditional Kolmogorov complexity K(child_X | parent_Y).

Pre-transition (random soup): children are unpredictable from parents,
  conditional K is close to K(child).
Post-transition (replicators): child_A ≈ parent_A, so
  K(child_A | parent_A) collapses while K(child_A | parent_B) stays high.
"""

import argparse
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def rolling(x: np.ndarray, window: int) -> np.ndarray:
    if window <= 1 or len(x) < window:
        return x
    return np.asarray(pd.Series(x).rolling(window, min_periods=1).mean())


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", help="path to compositionality CSV")
    p.add_argument("--out", default="compositionality.png",
                   help="output figure path")
    p.add_argument("--window", type=int, default=200,
                   help="rolling-mean window in samples (default 200)")
    p.add_argument("--title", default="Compositionality during BFF evolution")
    p.add_argument("--run-csv", default=None,
                   help="optional path to the standard run CSV produced by "
                        "--log; if provided, overlays selfrep count and "
                        "brotli bpb across the phase transition")
    p.add_argument("--num", type=int, default=None,
                   help="number of programs (needed to convert epoch->"
                        "interaction_number when --run-csv is provided)")
    args = p.parse_args()

    df = pd.read_csv(args.csv)
    if df.empty:
        print(f"empty CSV: {args.csv}", file=sys.stderr)
        return 1
    x = df["interaction_number"].to_numpy()

    # Average over A and B (both children play symmetric roles).
    K_child = 0.5 * (df["K_childA"] + df["K_childB"]).to_numpy()
    K_given_own = 0.5 * (df["K_childA_given_A"]
                        + df["K_childB_given_B"]).to_numpy()
    K_given_other = 0.5 * (df["K_childA_given_B"]
                          + df["K_childB_given_A"]).to_numpy()
    K_given_both = 0.5 * (df["K_childA_given_AB"]
                         + df["K_childB_given_AB"]).to_numpy()

    run_df = None
    if args.run_csv is not None:
        if args.num is None:
            print("--num is required when --run-csv is provided",
                  file=sys.stderr)
            return 2
        run_df = pd.read_csv(args.run_csv)
        run_df["interaction_number"] = run_df["epoch"] * (args.num // 2)

    nrows = 3 if run_df is not None else 2
    fig, axes = plt.subplots(nrows, 1, figsize=(11, 4.5 * nrows / 2 + 1),
                             sharex=True)

    ax = axes[0]
    ax.plot(x, rolling(K_child, args.window), label="K(child)", lw=1.4)
    ax.plot(x, rolling(K_given_own, args.window),
            label="K(child | own parent)", lw=1.4)
    ax.plot(x, rolling(K_given_other, args.window),
            label="K(child | other parent)", lw=1.4)
    ax.plot(x, rolling(K_given_both, args.window),
            label="K(child | parent_A, parent_B)", lw=1.4)
    ax.set_ylabel("compressed bytes (zlib)")
    ax.set_title(args.title)
    ax.legend(loc="best", fontsize=9)
    ax.grid(alpha=0.3)

    ax = axes[1]
    # Mutual-information-like quantity: how much less work is it to describe
    # the child once we know the parents?
    mi_own = K_child - K_given_own
    mi_other = K_child - K_given_other
    mi_both = K_child - K_given_both
    ax.plot(x, rolling(mi_own, args.window),
            label="K(child) - K(child | own parent)", lw=1.4)
    ax.plot(x, rolling(mi_other, args.window),
            label="K(child) - K(child | other parent)", lw=1.4)
    ax.plot(x, rolling(mi_both, args.window),
            label="K(child) - K(child | both parents)", lw=1.4)
    ax.set_xlabel("interaction number")
    ax.set_ylabel("predictability of child from parent (bytes)")
    ax.legend(loc="best", fontsize=9)
    ax.grid(alpha=0.3)
    ax.axhline(0, color="k", lw=0.5)

    if run_df is not None:
        ax = axes[2]
        ax.plot(run_df["interaction_number"],
                run_df["number_selfreps"], color="tab:red",
                label="number of self-replicators", lw=1.4)
        ax.set_ylabel("self-replicators", color="tab:red")
        ax.tick_params(axis="y", labelcolor="tab:red")
        ax.set_xlabel("interaction number")
        ax2 = ax.twinx()
        bpb = run_df["brotli_size"] * 8.0 / (run_df["soup_size"] * 64)
        ax2.plot(run_df["interaction_number"], bpb, color="tab:blue",
                 label="brotli bpb (whole soup)", lw=1.4)
        ax2.set_ylabel("brotli bits-per-byte", color="tab:blue")
        ax2.tick_params(axis="y", labelcolor="tab:blue")
        ax.grid(alpha=0.3)
        # mark transition if visible
        sr = run_df["number_selfreps"].to_numpy()
        threshold = max(100, sr.max() * 0.1)
        idx = np.argmax(sr > threshold) if (sr > threshold).any() else None
        if idx:
            xt = run_df["interaction_number"].iloc[idx]
            for a in axes:
                a.axvline(xt, color="k", lw=0.8, ls="--", alpha=0.5)
            axes[0].annotate(f"phase\ntransition\n~{xt:.2e}",
                             xy=(xt, axes[0].get_ylim()[1] * 0.7),
                             xytext=(10, 0), textcoords="offset points",
                             fontsize=9, color="k", alpha=0.7)

    fig.tight_layout()
    fig.savefig(args.out, dpi=140)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
