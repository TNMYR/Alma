
from typing import Mapping


def valiadate_graph(process: Mapping) -> None:
    steps = process["steps"]
    ids = [step["step_id"] for step in steps]


    seen = set()
    # 1 step_id уникальны
    for index, step_id in enumerate(ids):
        if step_id in seen:
            raise ValueError(f"steps[{index}].step_id: duplicate step_id {step_id!r}")
        seen.add(step_id)

    # 2 все ссылки существуют
    for index, step in enumerate(steps):
        for pos, target in enumerate(step["next_steps"]):
            if target not in seen:
                raise ValueError(
                    f"steps[{index}].next_steps[{pos}]: unknown step_id {target!r}"
                )

    # 3 граф линейный
    for index, step in enumerate(steps):
        expected = [ids[index + 1]] if index + 1 < len(steps) else []
        actual = list(step["next_steps"])
        if actual != expected:
            raise ValueError(
                f"steps[{index}].next_steps: expected {expected}, got {actual}"
            )