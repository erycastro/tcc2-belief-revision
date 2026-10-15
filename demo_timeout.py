from timetable_revision.experiments.runner import (
    run_experiment_with_timeout,
)


def main():
    result = run_experiment_with_timeout(
        "data/sigaa_real_multi",
        "partial-meet",
        timeout_seconds=60,
    )

    print(result)


if __name__ == "__main__":
    main()