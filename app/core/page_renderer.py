import os
from flask import render_template_string


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def render_with_layout(app, file_path, title="页面", active_page=""):

    full_page_path = os.path.join(BASE_DIR, file_path)
    layout_path = os.path.join(BASE_DIR, "frontend/layout/base.html")

    with open(full_page_path, "r", encoding="utf-8") as f:
        content = f.read()

    with open(layout_path, "r", encoding="utf-8") as f:
        layout = f.read()

    return render_template_string(
        layout,
        title=title,
        content=content,
        active_page=active_page
    )

