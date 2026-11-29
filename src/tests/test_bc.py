from unittest.mock import MagicMock, patch

import pytest

from src.bc import bc
from src.data.DataTypes import Distance
from src.data.UnitSystem import metric

Q_ = metric.Quantity


def test_db_read_instant_returns_none_when_repository_has_no_value():
    with patch("src.bc.bc.DBRepository.db_read_instant", return_value=None):
        assert bc.db_read_instant(Distance()) is None


@pytest.fixture
def mock_data_type():
    """Mock instance representing an OBD queryable / DB writeable data type."""
    mock_type = MagicMock()
    mock_type.__class__.__name__ = "Speed"
    return mock_type


class TestRequestInstant:

    @patch("src.bc.bc.BTRepository.query")
    def test_request_instant_returns_repository_data(self, mock_bt_query, mock_data_type):
        mock_bt_query.return_value = 60.0

        result = bc.request_instant(mock_data_type)

        mock_bt_query.assert_called_once_with(mock_data_type, False)
        assert result == 60.0

    @patch("src.bc.bc.BTRepository.query")
    def test_request_instant_forwards_force(self, mock_bt_query, mock_data_type):
        bc.request_instant(mock_data_type, force=True)

        mock_bt_query.assert_called_once_with(mock_data_type, True)


# TODO:  Write this without pollers
# class TestRequestHistorical:
#
#
#     @patch("src.bc.bc.DBRepository.db_read_one_in_range")
#     @patch("src.bc.bc.get_poller")
#     @patch("src.bc.bc.time.time")
#     def test_request_historical_default_frequency(
#         self, mock_time, mock_get_poller, mock_db_read, mock_data_type
#     ):
#         mock_time.return_value = 1000.0
#         mock_get_poller.return_value = None  # Falls back to default polling frequency
#         mock_db_read.side_effect = [10, 20, 30]
#
#         # Use a real Pint Quantity instead of a mock float
#         timescale = Q_(30, "second")
#
#         result = bc.request_historical(mock_data_type, timescale, resolution=3)
#
#         assert len(result) == 3
#         assert result == [10, 20, 30]
#         assert mock_db_read.call_count == 3
#
#     @patch("src.bc.bc.DBRepository.db_read_one_in_range")
#     @patch("src.bc.bc.get_poller")
#     @patch("src.bc.bc.time.time")
#     def test_request_historical_custom_poller_frequency(
#         self, mock_time, mock_get_poller, mock_db_read, mock_data_type
#     ):
#         mock_time.return_value = 1000.0
#
#         mock_poller = MagicMock()
#         mock_poller.frequency = 2.0
#         mock_get_poller.return_value = mock_poller
#
#         timescale = Q_(10, "second")
#         mock_db_read.return_value = 100
#
#         result = bc.request_historical(mock_data_type, timescale, resolution=2)
#
#         assert len(result) == 2
#         assert mock_db_read.call_count == 2
#         mock_get_poller.assert_called_once_with(mock_data_type)
#
#     @patch("src.bc.bc.DBRepository.db_read_one_in_range")
#     @patch("src.bc.bc.get_poller")
#     def test_request_historical_handles_empty_db_records(
#         self, mock_get_poller, mock_db_read, mock_data_type
#     ):
#         mock_get_poller.return_value = None
#         mock_db_read.return_value = None
#
#         timescale = Q_(60, "second")
#
#         result = bc.request_historical(mock_data_type, timescale, resolution=2)
#
#         assert result == [None, None]
