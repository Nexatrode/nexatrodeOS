"""Shared logical-pixel dock geometry for desktop input scenarios."""


def item_center(viewport, app_count, one_based_index):
    if app_count < 2 or app_count > 4:
        raise ValueError("desktop dock supports two through four apps")
    if one_based_index < 1 or one_based_index > app_count:
        raise ValueError("dock item index is outside the app set")
    width, height = viewport
    logical_width = width // 2
    logical_height = height // 2
    dock_width = 24 + 84 * app_count
    return ((logical_width - dock_width) // 2 + 54 + 84 * (one_based_index - 1),
            logical_height - 72)
