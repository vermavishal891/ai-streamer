from __future__ import annotations


def snapshot_to_prometheus(snapshot: dict[str, int]) -> str:
    lines: list[str] = []
    for key in sorted(snapshot):
        metric_name = f"ai_streamer_{key}_total"
        lines.append(f"# TYPE {metric_name} gauge")
        lines.append(f"{metric_name} {int(snapshot[key])}")
    return "\n".join(lines) + "\n"
