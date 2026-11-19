from streamlit.runtime.state.common import user_key_from_element_id
from streamlit.testing.v1 import AppTest


def choose_page(app: AppTest, page: str) -> AppTest:
    return app.sidebar.radio(key="navigation").set_value(page).run()


def active_view(app: AppTest) -> str:
    return str(app.session_state["sidebar_page"])


def page_actions(app: AppTest):
    return [
        button
        for button in app.main.button
        if button.key != "sidebar-toggle" and not (button.key or "").startswith("workspace-")
    ]


def select_news_row(app: AppTest, index: int = 0) -> AppTest:
    table_key = user_key_from_element_id(app.dataframe[0].proto.id)
    assert table_key and table_key.startswith("reader-table-")
    app.session_state[table_key] = {"selection": {"rows": [index], "columns": [], "cells": []}}
    return app.run()
