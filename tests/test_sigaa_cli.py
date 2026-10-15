from timetable_revision.sigaa_cli import (
    main,
)


def test_runs_allocation_cli_with_kernel(
    capsys,
):
    main(
        [
            "data/sigaa",
            "kernel",
        ]
    )

    output = (
        capsys.readouterr().out
    )

    assert "Alterações realizadas: 1" in output
    assert "QXD0176" in output
    assert "Turma 01A" in output
    assert "RENAN GOMES VIEIRA" in output
    assert "ATILIO GOMES LUIZ" in output
    assert "SIGAA REVISADO" in output


def test_runs_allocation_cli_with_partial_meet(
    capsys,
):
    main(
        [
            "data/sigaa",
            "partial-meet",
        ]
    )

    output = (
        capsys.readouterr().out
    )

    assert "Alterações realizadas: 1" in output
    assert "QXD0176" in output
    assert "Turma 01A" in output
    assert "RENAN GOMES VIEIRA" in output
    assert "ATILIO GOMES LUIZ" in output
    assert "SIGAA REVISADO" in output