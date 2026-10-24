from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


RESULTS_DIR = Path(
    "results/final_battery_108_s50"
)

SUMMARY_PATH = (
    RESULTS_DIR / "summary.csv"
)

PLOTS_DIR = (
    RESULTS_DIR / "plots"
)

PLOTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


df = pd.read_csv(
    SUMMARY_PATH,
    sep=";",
    encoding="utf-8-sig",
)

df = df[
    df["status"] == "solved"
].copy()


ALGORITHM_LABELS = {
    "kernel-reiter": "Kernel",
    "partial-meet-reiter": "Partial Meet",
}

PERTURBATION_LABELS = {
    "invalid_time": "Invalid Time",
    "invalid_room": "Invalid Room",
}


df["algorithm_label"] = (
    df["algorithm"]
    .map(
        ALGORITHM_LABELS
    )
)

df["perturbation_label"] = (
    df["perturbation_type"]
    .map(
        PERTURBATION_LABELS
    )
)


# ============================================================
# 1. BOXPLOT DE RUNTIME
# ============================================================

groups = []
box_labels = []

for perturbation in [
    "invalid_time",
    "invalid_room",
]:
    for algorithm in [
        "kernel-reiter",
        "partial-meet-reiter",
    ]:
        subset = df[
            (
                df["perturbation_type"]
                == perturbation
            )
            &
            (
                df["algorithm"]
                == algorithm
            )
        ]

        groups.append(
            subset[
                "runtime_seconds"
            ].to_numpy()
        )

        box_labels.append(
            (
                f"{PERTURBATION_LABELS[perturbation]}\n"
                f"{ALGORITHM_LABELS[algorithm]}"
            )
        )


fig, ax = plt.subplots(
    figsize=(10, 6)
)

ax.boxplot(
    groups,
    tick_labels=box_labels,
)

ax.set_ylabel(
    "Tempo de execução (s)"
)

ax.set_title(
    "Distribuição do tempo de execução"
)

ax.grid(
    axis="y",
    alpha=0.25,
)

fig.tight_layout()

fig.savefig(
    PLOTS_DIR
    / "runtime_boxplot.png",
    dpi=300,
    bbox_inches="tight",
)

plt.close(fig)


# ============================================================
# 2. RUNTIME MÉDIO POR TIPO
# ============================================================

summary = (
    df.groupby(
        [
            "perturbation_type",
            "algorithm",
        ]
    )[
        "runtime_seconds"
    ]
    .agg(
        [
            "mean",
            "std",
        ]
    )
    .reset_index()
)


perturbations = [
    "invalid_time",
    "invalid_room",
]

x = np.arange(
    len(perturbations)
)

width = 0.35


kernel_means = []
kernel_stds = []

pm_means = []
pm_stds = []

for perturbation in perturbations:
    kernel_row = summary[
        (
            summary[
                "perturbation_type"
            ]
            == perturbation
        )
        &
        (
            summary[
                "algorithm"
            ]
            == "kernel-reiter"
        )
    ].iloc[0]

    pm_row = summary[
        (
            summary[
                "perturbation_type"
            ]
            == perturbation
        )
        &
        (
            summary[
                "algorithm"
            ]
            == "partial-meet-reiter"
        )
    ].iloc[0]

    kernel_means.append(
        kernel_row["mean"]
    )

    kernel_stds.append(
        kernel_row["std"]
    )

    pm_means.append(
        pm_row["mean"]
    )

    pm_stds.append(
        pm_row["std"]
    )


fig, ax = plt.subplots(
    figsize=(9, 6)
)

kernel_bars = ax.bar(
    x - width / 2,
    kernel_means,
    width,
    yerr=kernel_stds,
    capsize=5,
    label="Kernel",
)

pm_bars = ax.bar(
    x + width / 2,
    pm_means,
    width,
    yerr=pm_stds,
    capsize=5,
    label="Partial Meet",
)

ax.set_xticks(
    x
)

ax.set_xticklabels(
    [
        "Invalid Time",
        "Invalid Room",
    ]
)

ax.set_ylabel(
    "Tempo médio de execução (s)"
)

ax.set_title(
    "Tempo médio por operador e tipo de perturbação"
)

ax.legend()

ax.grid(
    axis="y",
    alpha=0.25,
)

ax.bar_label(
    kernel_bars,
    fmt="%.1f",
    padding=3,
)

ax.bar_label(
    pm_bars,
    fmt="%.1f",
    padding=3,
)

fig.tight_layout()

fig.savefig(
    PLOTS_DIR
    / "runtime_mean.png",
    dpi=300,
    bbox_inches="tight",
)

plt.close(fig)


# ============================================================
# 3. COMPARAÇÃO PAREADA
# ============================================================

for perturbation in perturbations:
    subset = df[
        df["perturbation_type"]
        == perturbation
    ]

    kernel = (
        subset[
            subset["algorithm"]
            == "kernel-reiter"
        ][
            [
                "scenario_id",
                "runtime_seconds",
            ]
        ]
        .rename(
            columns={
                "runtime_seconds":
                    "kernel_runtime"
            }
        )
    )

    partial = (
        subset[
            subset["algorithm"]
            == "partial-meet-reiter"
        ][
            [
                "scenario_id",
                "runtime_seconds",
            ]
        ]
        .rename(
            columns={
                "runtime_seconds":
                    "pm_runtime"
            }
        )
    )

    paired = kernel.merge(
        partial,
        on="scenario_id",
        validate="one_to_one",
    )

    fig, ax = plt.subplots(
        figsize=(7, 7)
    )

    ax.scatter(
        paired[
            "kernel_runtime"
        ],
        paired[
            "pm_runtime"
        ],
        alpha=0.75,
    )

    maximum = max(
        paired[
            "kernel_runtime"
        ].max(),
        paired[
            "pm_runtime"
        ].max(),
    )

    minimum = min(
        paired[
            "kernel_runtime"
        ].min(),
        paired[
            "pm_runtime"
        ].min(),
    )

    ax.plot(
        [
            minimum,
            maximum,
        ],
        [
            minimum,
            maximum,
        ],
        linestyle="--",
    )

    ax.set_xlabel(
        "Kernel (s)"
    )

    ax.set_ylabel(
        "Partial Meet (s)"
    )

    ax.set_title(
        (
            "Runtime cenário a cenário — "
            f"{PERTURBATION_LABELS[perturbation]}"
        )
    )

    ax.grid(
        alpha=0.25,
    )

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR
        / (
            "paired_runtime_"
            f"{perturbation}.png"
        ),
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


# ============================================================
# 4. RUNTIME × QUANTIDADE DE PERTURBAÇÕES
# ============================================================

for perturbation in perturbations:
    fig, ax = plt.subplots(
        figsize=(9, 6)
    )

    subset = df[
        df["perturbation_type"]
        == perturbation
    ]

    for algorithm in [
        "kernel-reiter",
        "partial-meet-reiter",
    ]:
        algorithm_data = subset[
            subset["algorithm"]
            == algorithm
        ]

        ax.scatter(
            algorithm_data[
                "perturbation_count"
            ],
            algorithm_data[
                "runtime_seconds"
            ],
            alpha=0.7,
            label=(
                ALGORITHM_LABELS[
                    algorithm
                ]
            ),
        )

    ax.set_xlabel(
        "Número de perturbações no cenário"
    )

    ax.set_ylabel(
        "Tempo de execução (s)"
    )

    ax.set_title(
        (
            "Runtime × número de perturbações — "
            f"{PERTURBATION_LABELS[perturbation]}"
        )
    )

    ax.legend()

    ax.grid(
        alpha=0.25,
    )

    fig.tight_layout()

    fig.savefig(
        PLOTS_DIR
        / (
            "runtime_vs_perturbations_"
            f"{perturbation}.png"
        ),
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)


print(
    "Plots salvos em:",
    PLOTS_DIR
)