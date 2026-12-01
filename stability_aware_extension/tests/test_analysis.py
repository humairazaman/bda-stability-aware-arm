"""Small tests for report figure generation and safe evidence summaries."""

from xml.etree import ElementTree as ET

from stability_aware_extension.analysis import render_horizontal_bars


def test_svg_bar_figure_is_well_formed_and_contains_title(tmp_path):
    output = tmp_path / "chart.svg"
    render_horizontal_bars("Retention test", "fraction", [("fold A", 0.75)], output)
    root = ET.parse(output).getroot()
    assert root.tag.endswith("svg")
    assert "Retention test" in "".join(root.itertext())
