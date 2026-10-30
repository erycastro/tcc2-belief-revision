
"""Gera graficos comparativos dos tres operadores."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ALGORITHMS = {
    "kernel-reiter": "Kernel",
    "partial-meet-reiter": "Partial Meet",
    "maxsat-rc2": "MaxSAT/RC2",
}

TYPES = {
    "invalid_time": "InvalidTime",
    "invalid_room": "InvalidRoom",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        args.summary,
        sep=";",
        encoding="utf-8-sig",
    )

    required = {
        "scenario_id",
        "algorithm",
        "perturbation_type",
        "status",
        "runtime_seconds",
        "total_changes",
        "perturbation_count",
    }

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colunas ausentes: {sorted(missing)}")

    df = df[df["algorithm"].isin(ALGORITHMS)].copy()

    print("Resultados por metodo:")
    print(df.groupby(["algorithm", "status"]).size())

    if (df["status"] != "solved").any():
        print("Aviso: graficos consideram apenas solved.")

    df = df[df["status"] == "solved"].copy()

    for column in (
        "runtime_seconds",
        "total_changes",
        "perturbation_count",
    ):
        df[column] = pd.to_numeric(df[column], errors="raise")

    summary = (
        df.groupby(["algorithm", "perturbation_type"])
        .agg(
            scenarios=("scenario_id", "nunique"),
            mean_runtime=("runtime_seconds", "mean"),
            median_runtime=("runtime_seconds", "median"),
            mean_hd=("total_changes", "mean"),
            mean_perturbations=("perturbation_count", "mean"),
        )
        .reset_index()
    )

    summary.to_csv(
        args.output_dir / "metricas_por_metodo.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    # Grafico 1: tempo medio por tipo.
    fig, ax = plt.subplots(figsize=(10, 5.5))
    width = 0.24

    for index, (algorithm, label) in enumerate(ALGORITHMS.items()):
        means = []
        for disruption in TYPES:
            subset = df[
                (df["algorithm"] == algorithm)
                & (df["perturbation_type"] == disruption)
            ]
            means.append(subset["runtime_seconds"].mean())

        positions = [
            x + (index - 1) * width
            for x in range(len(TYPES))
        ]

        bars = ax.bar(
            positions,
            means,
            width,
            label=label,
        )

        ax.bar_label(
            bars,
            fmt="%.1f",
            padding=3,
            fontsize=9,
        )

    ax.set_xticks(range(len(TYPES)))
    ax.set_xticklabels(list(TYPES.values()))
    ax.set_ylabel("Tempo medio (segundos)")
    ax.set_title("Tempo medio por metodo e perturbacao")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(
        args.output_dir / "tempo_medio.png",
        dpi=200,
    )
    plt.close(fig)

    # Grafico 2: distribuicao do tempo.
    fig, ax = plt.subplots(figsize=(10, 5.5))

    values = [
        df.loc[
            df["algorithm"] == algorithm,
            "runtime_seconds",
        ].to_numpy()
        for algorithm in ALGORITHMS
    ]

    ax.boxplot(
        values,
        showfliers=False,
    )

    ax.set_xticks(range(1, len(ALGORITHMS) + 1))
    ax.set_xticklabels(list(ALGORITHMS.values()))
    ax.set_ylabel("Tempo de execucao (segundos)")
    ax.set_title("Distribuicao do tempo nos cenarios")
    ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()
    fig.savefig(
        args.output_dir / "tempo_boxplot.png",
        dpi=200,
    )
    plt.close(fig)

    # Grafico 3: HD versus numero de perturbacoes.
    # Usa RC2 para nao sobrepor pontos equivalentes
    # dos tres algoritmos.
    rc2 = df[df["algorithm"] == "maxsat-rc2"]

    fig, ax = plt.subplots(figsize=(9, 5.5))

    for disruption, label in TYPES.items():
        subset = rc2[
            rc2["perturbation_type"] == disruption
        ]

        ax.scatter(
            subset["perturbation_count"],
            subset["total_changes"],
            label=label,
            alpha=0.8,
        )

    ax.set_xlabel("Numero de perturbacoes no cenario")
    ax.set_ylabel("Distancia de Hamming minima")
    ax.set_title("HD minima versus perturbacoes")
    ax.legend()
    ax.grid(alpha=0.2)

    fig.tight_layout()
    fig.savefig(
        args.output_dir / "hd_vs_perturbacoes.png",
        dpi=200,
    )
    plt.close(fig)

    # Checagem de concordancia da HD.
    pivot = df.pivot(
        index="scenario_id",
        columns="algorithm",
        values="total_changes",
    )

    complete = pivot.dropna()

    agreements = (
        complete.nunique(axis=1) == 1
    ).sum()

    print("\nConcordancia de HD:")
    print(f"{agreements}/{len(complete)} cenarios completos")

    print("\nTempos medios gerais:")
    print(
        df.groupby("algorithm")["runtime_seconds"]
        .mean()
        .round(3)
    )

    print("\nResumo por tipo:")
    print(summary.to_string(index=False))

    print(f"\nGraficos salvos em: {args.output_dir}")


if __name__ == "__main__":
    main()
