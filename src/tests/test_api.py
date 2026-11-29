
from unittest.mock import patch

import pytest

import api
from src.data.DTCCommand import DTCCommand
from src.data.DataTypes import Speed


@patch("src.bc.bc.request_instant", return_value=None)
def test_request_instant_defaults_force_to_false(mock_request):
    data = Speed()
    assert api.request_instant(data) is None

    mock_request.assert_called_once_with(data, False)


@patch("src.bc.bc.request_instant", return_value=None)
def test_request_instant_forwards_force_flag(mock_request):
    data = Speed()
    assert api.request_instant(data, force=True) is None

    mock_request.assert_called_once_with(data, True)


@patch("src.bc.bc.BTRepository.query_dtc")
def test_query_dtc_get(mock_query_dtc):
    mock_query_dtc.return_value = [("P0300", "Random/Multiple Cylinder Misfire Detected")]

    result = api.get_dtc()

    mock_query_dtc.assert_called_once_with(DTCCommand.GET_DTC)
    assert result == [("P0300", "Random/Multiple Cylinder Misfire Detected")]

@patch("src.bc.bc.BTRepository.bt_connection_status")
def test_bt_connection_status(mock_status):
    mock_status.return_value = True
    assert api.bt_connection_status() is True

@patch("src.bc.bc.BTRepository.bt_open")
def test_bt_open(mock_bt_open):
    mock_bt_open.return_value = True
    assert api.bt_open() is True

@patch("src.bc.bc.BTRepository.bt_close")
def test_bt_close(mock_bt_close):
    mock_bt_close.return_value = True
    assert api.bt_close() is True

@patch("src.bc.bc.DBRepository.db_connection_status")
def test_db_connection_status(mock_status):
    mock_status.return_value = False
    assert api.db_connection_status() is False

@patch("src.bc.bc.DBRepository.db_open")
def test_db_open(mock_db_open):
    mock_db_open.return_value = True
    assert api.db_open("test.db") is True
    mock_db_open.assert_called_once_with("test.db")

@patch("src.bc.bc.DBRepository.db_close")
def test_db_close(mock_db_close):
    api.db_close()
    mock_db_close.assert_called_once()
