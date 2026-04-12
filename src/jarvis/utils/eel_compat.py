"""
Compatibility wrapper for Eel.

Allows verification scripts and non-UI modules to import cleanly even when the
Eel package is missing. Dashboard startup still fails with a clear message if
``eel.start`` is called without Eel installed.
"""

from __future__ import annotations


try:
    import eel as _eel  # type: ignore
    eel = _eel
    EEL_AVAILABLE = True
except ImportError:
    EEL_AVAILABLE = False

    class _EelStub:
        def expose(self, func=None):
            if func is None:
                def decorator(inner):
                    return inner
                return decorator
            return func

        def init(self, *args, **kwargs):
            return None

        def start(self, *args, **kwargs):
            raise RuntimeError(
                "Eel is not installed. Install dependencies from requirements.txt "
                "to run the Jarvis dashboard."
            )

        def __getattr__(self, name):
            def _noop(*args, **kwargs):
                return None
            return _noop

    eel = _EelStub()
