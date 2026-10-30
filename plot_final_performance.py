
"""Gera os gráficos comparativos de Kernel, Partial Meet e MaxSAT/RC2.

Usa somente os resultados já salvos; não executa os algoritmos.
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


DEFAULT_RESULTS_DIR = Path("results/final_battery_108_s50_maxsat_rc2")

ALGORITHMS = (
    "kernel-reiter",
    "partial-meet-reiter",
    "maxsat-rc2",
)

ALGORITHM_LABELS = {
    "kernel-reiter": "Kernel",
    "partial-meet-reiter": "Partial Meet",
    "maxsat-rc2": "MaxSAT/RC2",
}

PERTURBATIONS = (
    "invalid_time",
    "invalid_room",
)

PERTURBATION_LABELS = {
    "invalid_time": "Invalid Time",
    "invalid_room": "Invalid Room",
}

# O par Kernel x Partial Meet conserva os nomes antigos dos PNGs.
PAIRS = (
    ("kernel-reiter", "partial-meet-reiter", ""),
    ("kernel-reiter", "maxsat-rc2", "_kernel_vs_rc2"),
    ("partial-meet-reiter", "maxsat-rc2", "_partial_meet_vs_rc2"),
)


def save_figure(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def load_results(summary_path: Path) -> pd.DataFrame:
    df = pd.read_csv(summary_path, sep=";", encoding="utf-8-sig")

    required = {
        "scenario_id",
        "algorithm",
        "perturbation_type",
        "perturbation_count",
        "status",
        "runtime_seconds",
        "total_changes",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colunas ausentes no summary.csv: {sorted(missing)}")

    df = df[
        df["algorithm"].isin(ALGORITHMS)
        & df["perturbation_type"].isin(PERTURBATIONS)
    ].copy()

    duplicates = df.duplicated(subset=["scenario_id", "algorithm"])
    if duplicates.any():
        raise ValueError(
            "Há linhas duplicadas para o mesmo cenario e algoritmo: "
            f"{df.loc[duplicates, ['scenario_id', 'algorithm']].to_dict('records')}"
        )

    print("\nExecuções registradas (incluindo falhas):")
    print(df.groupby(["algorithm", "status"]).size().to_string())

    failed = df[df["status"] != "solved"]
    if not failed.empty:
        print(
            f"\nATENÇÃO: {len(failed)} execuções não resolvidas "
            "serão excluídas dos gráficos de tempo e HD."
        )

    df = df[df["status"] == "solved"].copy()
    if df.empty:
        raise ValueError("Nenhuma execução com status='solved'.")

    for column in ("runtime_seconds", "total_changes", "perturbation_count"):
        df[column] = pd.to_numeric(df[column], errors="raise")

    missing_groups = [
        (perturbation, algorithm)
        for perturbation in PERTURBATIONS
        for algorithm in ALGORITHMS
        if df[
            (df["perturbation_type"] == perturbation)
            & (df["algorithm"] == algorithm)
        ].empty
    ]
    if missing_groups:
        raise ValueError(f"Grupos sem execuções resolvidas: {missing_groups}")

    return df


def plot_runtime_boxplot(df: pd.DataFrame, plots_dir: Path) -> None:
    groups = []
    labels = []

    for perturbation in PERTURBATIONS:
        for algorithm in ALGORITHMS:
            group = df[
                (df["perturbation_type"] == perturbation)
                & (df["algorithm"] == algorithm)
            ]
            groups.append(group["runtime_seconds"].to_numpy())
            labels.append(
                f"{PERTURBATION_LABELS[perturbation]}\n"
                f"{ALGORITHM_LABELS[algorithm]}"
            )

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.boxplot(groups, tick_labels=labels)
    ax.set_ylabel("Tempo de execução (s)")
    ax.set_title("Distribuição do tempo de execução por operador")
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, plots_dir / "runtime_boxplot.png")


def plot_runtime_mean(df: pd.DataFrame, plots_dir: Path) -> pd.DataFrame:
    stats = (
        df.groupby(["perturbation_type", "algorithm"])["runtime_seconds"]
        .agg(["count", "mean", "std", "median"])
        .reset_index()
    )
    stats["std"] = stats["std"].fillna(0.0)

    x = np.arange(len(PERTURBATIONS))
    width = 0.25
    fig, ax = plt.subplots(figsize=(10, 6))

    for index, algorithm in enumerate(ALGORITHMS):
        means = []
        stds = []
        for perturbation in PERTURBATIONS:
            row = stats[
                (stats["perturbation_type"] == perturbation)
                & (stats["algorithm"] == algorithm)
            ].iloc[0]
            means.append(row["mean"])
            stds.append(row["std"])

        bars = ax.bar(
            x + (index - 1) * width,
            means,
            width,
            yerr=stds,
            capsize=4,
            label=ALGORITHM_LABELS[algorithm],
        )
        ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels([PERTURBATION_LABELS[p] for p in PERTURBATIONS])
    ax.set_ylabel("Tempo médio de execução (s)")
    ax.set_title("Tempo médio por operador e tipo de perturbação")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, plots_dir / "runtime_mean.png")

    stats.to_csv(
        plots_dir / "runtime_summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )
    return stats


def plot_paired_runtimes(df: pd.DataFrame, plots_dir: Path) -> None:
    for perturbation in PERTURBATIONS:
        subset = df[df["perturbation_type"] == perturbation]

        for algorithm_x, algorithm_y, suffix in PAIRS:
            left = subset[subset["algorithm"] == algorithm_x][
                ["scenario_id", "runtime_seconds"]
            ].rename(columns={"runtime_seconds": "runtime_x"})
            right = subset[subset["algorithm"] == algorithm_y][
                ["scenario_id", "runtime_seconds"]
            ].rename(columns={"runtime_seconds": "runtime_y"})

            paired = left.merge(right, on="scenario_id", validate="one_to_one")
            if paired.empty:
                print(
                    "AVISO: nenhum cenário pareado para "
                    f"{perturbation}, {algorithm_x} x {algorithm_y}."
                )
                continue

            fig, ax = plt.subplots(figsize=(7, 7))
            ax.scatter(
                paired["runtime_x"],
                paired["runtime_y"],
                alpha=0.75,
            )

            minimum = min(
                paired["runtime_x"].min(),
                paired["runtime_y"].min(),
            )
            maximum = max(
                paired["runtime_x"].max(),
                paired["runtime_y"].max(),
            )
            ax.plot(
                [minimum, maximum],
                [minimum, maximum],
                linestyle="--",
            )

            ax.set_xlabel(f"{ALGORITHM_LABELS[algorithm_x]} (s)")
            ax.set_ylabel(f"{ALGORITHM_LABELS[algorithm_y]} (s)")
            ax.set_title(
                f"Comparação pareada — {PERTURBATION_LABELS[perturbation]}\n"
                f"{len(paired)} cenários comuns"
            )
            ax.grid(alpha=0.25)
            save_figure(
                fig,
                plots_dir / f"paired_runtime_{perturbation}{suffix}.png",
            )


def plot_runtime_vs_perturbations(df: pd.DataFrame, plots_dir: Path) -> None:
    for perturbation in PERTURBATIONS:
        subset = df[df["perturbation_type"] == perturbation]
        fig, ax = plt.subplots(figsize=(9, 6))

        for algorithm in ALGORITHMS:
            group = subset[subset["algorithm"] == algorithm]
            ax.scatter(
                group["perturbation_count"],
                group["runtime_seconds"],
                alpha=0.7,
                label=ALGORITHM_LABELS[algorithm],
            )

        ax.set_xlabel("Número de perturbações no cenário")
        ax.set_ylabel("Tempo de execução (s)")
        ax.set_title(
            "Runtime × número de perturbações — "
            f"{PERTURBATION_LABELS[perturbation]}"
        )
        ax.legend()
        ax.grid(alpha=0.25)
        save_figure(
            fig,
            plots_dir / f"runtime_vs_perturbations_{perturbation}.png",
        )


def check_hd_agreement(df: pd.DataFrame, plots_dir: Path) -> None:
    hd = df.pivot(
        index=["perturbation_type", "scenario_id"],
        columns="algorithm",
        values="total_changes",
    ).reindex(columns=list(ALGORITHMS))

    hd["complete"] = hd[list(ALGORITHMS)].notna().all(axis=1)
    hd["hd_equal"] = (
        hd["complete"]
        & (hd[list(ALGORITHMS)].nunique(axis=1) == 1)
    )
    hd.to_csv(
        plots_dir / "hd_agreement.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    complete_count = int(hd["complete"].sum())
    equal_count = int(hd["hd_equal"].sum())
    print(f"\nConcordância da HD: {equal_count}/{complete_count} cenários completos")
    print(f"Cenários incompletos: {len(hd) - complete_count}")
    if equal_count != complete_count:
        print("ATENÇÃO: há divergências de HD; consulte hd_agreement.csv")

    # HD so e desenhada uma vez por cenario, evitando sobreposicao de
    # tres pontos iguais quando os métodos concordam.
    reference = df[df["algorithm"] == "maxsat-rc2"]
    for perturbation in PERTURBATIONS:
        group = reference[reference["perturbation_type"] == perturbation]
        fig, ax = plt.subplots(figsize=(9, 6))
        ax.scatter(
            group["perturbation_count"],
            group["total_changes"],
            alpha=0.75,
            label="MaxSAT/RC2",
        )
        ax.set_xlabel("Número de perturbações no cenário")
        ax.set_ylabel("Distância de Hamming")
        ax.set_title(
            "HD mínima × número de perturbações — "
            f"{PERTURBATION_LABELS[perturbation]}"
        )
        ax.legend()
        ax.grid(alpha=0.25)
        save_figure(
            fig,
            plots_dir / f"hd_vs_perturbations_{perturbation}.png",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summary",
        type=Path,
        default=DEFAULT_RESULTS_DIR / "summary.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR / "plots",
    )
    args = parser.parse_args()

    if not args.summary.is_file():
        raise FileNotFoundError(f"Summary nao encontrado: {args.summary}")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    df = load_results(args.summary)
    plot_runtime_boxplot(df, args.output_dir)
    stats = plot_runtime_mean(df, args.output_dir)
    plot_paired_runtimes(df, args.output_dir)
    plot_runtime_vs_perturbations(df, args.output_dir)
    check_hd_agreement(df, args.output_dir)

    print("\nTempo médio geral por operador (s):")
    print(
        df.groupby("algorithm")["runtime_seconds"]
        .mean()
        .reindex(ALGORITHMS)
        .round(3)
        .to_string()
    )
    print("\nTempo por operador e perturbação:")
    print(stats.to_string(index=False))
    print(f"\nGráficos salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
