"""Shared timing for cards whose pieces appear one after another, then replay together.

Every piece runs on the same cycle (T seconds, infinite), with its own start time written into
its keyframes rather than an animation-delay. So the whole card plays in order, holds, clears
at one moment, and starts again in step.
"""


def pct(t, cycle):
    return f"{max(0.0, min(100.0, t / cycle * 100)):.2f}%"


def keyframes(name, start, dur, cycle, clear_at, hidden="opacity:0", shown="opacity:1", fade=0.4):
    """Hidden until start, eases to shown over dur, holds until clear_at, fades back over fade."""
    return (f"@keyframes {name}{{0%,{pct(start, cycle)}{{{hidden}}}"
            f"{pct(start + dur, cycle)},{pct(clear_at, cycle)}{{{shown}}}"
            f"{pct(clear_at + fade, cycle)},100%{{{hidden}}}}}")


def style(name, cycle, easing="ease-out"):
    return f"animation:{name} {cycle}s {easing} infinite"
