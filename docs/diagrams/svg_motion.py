"""SMIL helpers for the animated documentation diagrams."""


def fraction(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def moving_dot(edge_id, fill, window, backwards, cycle):
    """Follow an arrow during its time window, then hide until the next lap."""
    a, b = (time / cycle for time in window)
    start, end = ("1", "0") if backwards else ("0", "1")
    if a == 0:
        times, points, shown = f"0;{fraction(b)};1", f"{start};{end};{end}", "1;0;0"
    else:
        times = f"0;{fraction(a)};{fraction(b)};1"
        points, shown = f"{start};{start};{end};{end}", "0;1;0;0"
    return (f'<circle class="dot" r="4.2" fill="{fill}" opacity="0">'
            f'<animateMotion dur="{cycle}s" repeatCount="indefinite" calcMode="linear" keyTimes="{times}" '
            f'keyPoints="{points}"><mpath href="#{edge_id}" xlink:href="#{edge_id}"/></animateMotion>'
            f'<animate attributeName="opacity" dur="{cycle}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{times}" values="{shown}"/></circle>')
