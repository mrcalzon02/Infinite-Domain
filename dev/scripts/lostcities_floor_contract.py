"""Native Lost Cities fixed-height placement contract (8.4.1)."""


def fixed_normal_floors(bands: int, scattered: bool) -> int:
    """City placement includes a top band; scattered placement does not."""
    if bands < 1:
        raise ValueError("structure must have at least one authored band")
    if not scattered and bands < 2:
        raise ValueError("one-band city structure requires an explicit empty top asset")
    return bands if scattered else bands - 1
