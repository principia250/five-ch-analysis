from unittest.mock import MagicMock, patch

from five_ch_analysis.cli import main


@patch("five_ch_analysis.cli.export_data_json")
@patch("five_ch_analysis.cli.aggregate_words")
@patch("five_ch_analysis.cli.init_db")
@patch("five_ch_analysis.cli.connect")
@patch("five_ch_analysis.cli.run_scrape")
def test_scrape_omits_kako_initial_limit_by_default(
    mock_run: MagicMock,
    mock_connect: MagicMock,
    _mock_init: MagicMock,
    _mock_analyze: MagicMock,
    _mock_export: MagicMock,
) -> None:
    conn = MagicMock()
    mock_connect.return_value = conn

    assert main(["scrape", "--days", "1"]) == 0

    mock_run.assert_called_once_with(conn, 1, kako_initial_limit=None)