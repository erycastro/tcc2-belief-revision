from dataclasses import dataclass


@dataclass(frozen=True)
class KernelRevisionResult:
    """Resultado de uma revisão exata por kernel."""

    kernels: tuple[tuple[object, ...], ...]
    removed_beliefs: tuple[object, ...]
    retained_beliefs: tuple[object, ...]
    model: tuple[int, ...]
