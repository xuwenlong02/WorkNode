"""Shared desktop control library. Import the submodule for the surface you need.

No eager imports: the standalone mirror and offscreen clients must not load
Markdown, QtWebEngine or AI when they only need the native controls or theme.
"""
