"""Lazy facade for the Jarvis tool layer."""


def execute_workflow(*args, **kwargs):
    from jarvis.tools.automation import execute_workflow as _execute_workflow

    return _execute_workflow(*args, **kwargs)


def execute_browser_action(*args, **kwargs):
    from jarvis.tools.browser import execute_browser_action as _execute_browser_action

    return _execute_browser_action(*args, **kwargs)


def review_browser_action(*args, **kwargs):
    from jarvis.tools.browser import review_browser_action as _review_browser_action

    return _review_browser_action(*args, **kwargs)


def execute_filesystem_action(*args, **kwargs):
    from jarvis.tools.file_ops import execute_filesystem_action as _execute_filesystem_action

    return _execute_filesystem_action(*args, **kwargs)


def review_filesystem_action(*args, **kwargs):
    from jarvis.tools.file_ops import review_filesystem_action as _review_filesystem_action

    return _review_filesystem_action(*args, **kwargs)


__all__ = [
    "execute_workflow",
    "execute_browser_action",
    "execute_filesystem_action",
    "review_browser_action",
    "review_filesystem_action",
]
