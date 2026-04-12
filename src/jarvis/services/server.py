"""
Compatibility wrapper for the local Jarvis API server.
"""

from jarvis.services.local_api import JarvisLocalAPIServer, start_local_api


def start_server(host=None, port=None):
    return start_local_api(host=host, port=port)


__all__ = ["JarvisLocalAPIServer", "start_local_api", "start_server"]


