"""Facts-shown metric for paired chatbot runs; deterministic, no model calls."""

from scripts.score_fact_coverage import answer_coverage, reader_text, shown

FACTS = [
    {"entity": "Hỗ trợ chẩn đoán", "value": "tối đa 20", "unit": "triệu won"},
    {"entity": "Hỗ trợ Đông y", "value": "tối đa 160", "unit": "triệu won"},
    {"entity": "TP Yeongju", "value": "chuyển sang hình thức chi trả sau khi nộp hóa đơn"},
    {"entity": "TP Yeongju", "value": "[Chưa có thông tin]"},
]


def test_reader_text_drops_metadata_lines_notes_and_lists() -> None:
    answer = (
        "Mức 20 triệu won. [1]\n\nTin đăng ngày 18/11/2026, có 160 nguồn độc lập đưa tin. [1]"
        "\n\n[Chưa có thông tin] Phần còn lại… Cần kiểm tra.\n\n- 18/11/2026: tin khác 160 [2]"
    )
    assert reader_text(answer) == "Mức 20 triệu won."


def test_a_fact_is_shown_by_its_numbers_or_most_of_its_words() -> None:
    text = "Mức tối đa 20 triệu won; hồ sơ chuyển sang chi trả sau khi nộp hóa đơn."
    assert shown(FACTS[0], text) and not shown(FACTS[1], text)
    assert shown(FACTS[2], text) and not shown(FACTS[3], text)


def test_coverage_counts_distinct_usable_facts() -> None:
    answer = "Mức tối đa 20 triệu won. [1]"
    assert answer_coverage(answer, [*FACTS, FACTS[0]]) == (1, 3)
