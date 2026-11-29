from streamlit.runtime.state.common import user_key_from_element_id
from streamlit.testing.v1 import AppTest


def choose_page(app: AppTest, page: str) -> AppTest:
    """Open a page; in the workspace an older page name is a view inside its new page."""
    from bc02.dashboard.workspace import PARENT

    radio = app.sidebar.radio(key="navigation")
    if page in radio.options:
        return radio.set_value(page).run()
    if radio.value != PARENT[page]:
        radio.set_value(PARENT[page]).run()
    if active_view(app) != page:
        app.segmented_control(key=f"views-{active_view(app)}").set_value(page).run()
    return app


def active_view(app: AppTest) -> str:
    return str(app.session_state["sidebar_page"])


def page_actions(app: AppTest):
    return [
        button
        for button in app.main.button
        if button.key != "sidebar-toggle"
        and not (button.key or "").startswith(("workspace-", "apply-filters-"))
    ]


def select_news_row(app: AppTest, index: int = 0) -> AppTest:
    table_key = user_key_from_element_id(app.dataframe[0].proto.id)
    assert table_key and table_key.startswith("reader-table-")
    app.session_state[table_key] = {"selection": {"rows": [index], "columns": [], "cells": []}}
    return app.run()


def native_layout(app: AppTest) -> AppTest:
    """Open the older Streamlit layout, whose sidebar and page views these tests drive."""
    app.query_params["layout"] = "native"
    return app


def native_app() -> AppTest:
    from pathlib import Path

    app = AppTest.from_file(Path("src/bc02/dashboard/app.py").resolve(), default_timeout=30)
    return native_layout(app)
