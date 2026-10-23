import pytest
from unittest.mock import MagicMock, patch, call
from src.bc import bc
from src.data.DTCCommand import DTCCommand
from src.data.UnitSystem import metric

Q_ = metric.Quantity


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
        
        mock_bt_query.assert_called_once_with(mock_data_type)
        assert result == 60.0


class TestRequestHistorical:

    @patch("src.bc.bc.DBRepository.db_read_one_in_range")
    @patch("src.bc.bc.get_poller")
    @patch("src.bc.bc.time.time")
    def test_request_historical_default_frequency(
        self, mock_time, mock_get_poller, mock_db_read, mock_data_type
    ):
        mock_time.return_value = 1000.0
        mock_get_poller.return_value = None  # Falls back to default polling frequency
        mock_db_read.side_effect = [10, 20, 30]

        # Use a real Pint Quantity instead of a mock float
        timescale = Q_(30, "second")

        result = bc.request_historical(mock_data_type, timescale, resolution=3)

        assert len(result) == 3
        assert result == [10, 20, 30]
        assert mock_db_read.call_count == 3

    @patch("src.bc.bc.DBRepository.db_read_one_in_range")
    @patch("src.bc.bc.get_poller")
    @patch("src.bc.bc.time.time")
    def test_request_historical_custom_poller_frequency(
        self, mock_time, mock_get_poller, mock_db_read, mock_data_type
    ):
        mock_time.return_value = 1000.0
        
        mock_poller = MagicMock()
        mock_poller.frequency = 2.0
        mock_get_poller.return_value = mock_poller

        timescale = Q_(10, "second")
        mock_db_read.return_value = 100

        result = bc.request_historical(mock_data_type, timescale, resolution=2)

        assert len(result) == 2
        assert mock_db_read.call_count == 2
        mock_get_poller.assert_called_once_with(mock_data_type)

    @patch("src.bc.bc.DBRepository.db_read_one_in_range")
    @patch("src.bc.bc.get_poller")
    def test_request_historical_handles_empty_db_records(
        self, mock_get_poller, mock_db_read, mock_data_type
    ):
        mock_get_poller.return_value = None
        mock_db_read.return_value = None

        timescale = Q_(60, "second")

        result = bc.request_historical(mock_data_type, timescale, resolution=2)

        assert result == [None, None]


class TestDTCAndPassthroughMethods:

    @patch("src.bc.bc.BTRepository.query_dtc")
    def test_query_dtc_get(self, mock_query_dtc):
        mock_query_dtc.return_value = [("P0300", "Random/Multiple Cylinder Misfire Detected")]
        
        result = bc.query_dtc(DTCCommand.GET_DTC)
        
        mock_query_dtc.assert_called_once_with(DTCCommand.GET_DTC)
        assert result == [("P0300", "Random/Multiple Cylinder Misfire Detected")]

    @patch("src.bc.bc.BTRepository.bt_connection_status")
    def test_bt_connection_status(self, mock_status):
        mock_status.return_value = True
        assert bc.bt_connection_status() is True

    @patch("src.bc.bc.BTRepository.bt_open")
    def test_bt_open(self, mock_bt_open):
        mock_bt_open.return_value = True
        assert bc.bt_open() is True

    @patch("src.bc.bc.BTRepository.bt_close")
    def test_bt_close(self, mock_bt_close):
        mock_bt_close.return_value = True
        assert bc.bt_close() is True

    @patch("src.bc.bc.DBRepository.db_connection_status")
    def test_db_connection_status(self, mock_status):
        mock_status.return_value = False
        assert bc.db_connection_status() is False

    @patch("src.bc.bc.DBRepository.db_open")
    def test_db_open(self, mock_db_open):
        mock_db_open.return_value = True
        assert bc.db_open("test.db") is True
        mock_db_open.assert_called_once_with("test.db")

    @patch("src.bc.bc.DBRepository.db_close")
    def test_db_close(self, mock_db_close):
        bc.db_close()
        mock_db_close.assert_called_once()