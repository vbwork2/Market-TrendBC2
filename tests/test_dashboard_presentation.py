"""Presentation links must use the supported published embed endpoints."""

import pytest

from bc02.dashboard.presentation import is_slide_embed_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://docs.google.com/presentation/d/e/ABC_123/embed?start=false", True),
        ("https://www.canva.com/design/ABC_123/DEF-456/view?embed", True),
        ("https://docs.google.com.evil.test/presentation/d/e/ABC/embed", False),
        ("https://www.canva.com/design/ABC/DEF/view", False),
        ("http://docs.google.com/presentation/d/e/ABC/embed", False),
        ("https://user@docs.google.com/presentation/d/e/ABC/embed", False),
    ],
)
def test_slide_embed_url(url, expected):
    assert is_slide_embed_url(url) is expected
