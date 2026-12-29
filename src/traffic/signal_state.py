"""Consecutive observations in detector order, independent of ROS."""


def update_counts(counts, label):
    stop, go, left = counts
    if label in {"red", "yellow"}:
        return stop + 1, 0, 0
    if label in {"green", "all_green"}:
        return 0, go + 1, 0
    if label == "left":
        return 0, 0, left + 1
    return counts
