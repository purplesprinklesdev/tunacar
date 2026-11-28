from unittest.mock import patch

import pytest

from src import api
from bc.edited_alert_poller import AlertPoller
from src.data.Alert import AlertType
from src.data.UnitSystem import metric


Q_ = metric.Quantity


class CoolantTemp:
    safe_range = (Q_(0, "degC"), Q_(110, "degC"))


class TestAlertPoller:
    @pytest.mark.parametrize(
        ("value", "expected_type"),
        [
            (Q_(-1, "degC"), AlertType.LOW),
            (Q_(111, "degC"), AlertType.HIGH),
        ],
    )
    @patch("src.bc.alert_poller.ALERTABLE_DATA_TYPES", (CoolantTemp,))
    @patch("src.bc.alert_poller.bc.request_instant")
    def test_out_of_range_value_calls_callback(
        self, mock_request, value, expected_type
    ):
        mock_request.return_value = value
        alerts = []
        poller = AlertPoller(alerts.append, frequency=1)

        poller.poll_once()

        mock_request.assert_called_once()
        assert isinstance(mock_request.call_args.args[0], CoolantTemp)
        assert len(alerts) == 1
        assert alerts[0].data_type is CoolantTemp
        assert alerts[0].alert_type is expected_type
        assert alerts[0].value == value
        assert alerts[0].timestamp.tzinfo is not None

    @patch("src.bc.alert_poller.ALERTABLE_DATA_TYPES", (CoolantTemp,))
    @patch("src.bc.alert_poller.bc.request_instant")
    def test_safe_and_unavailable_values_do_not_alert(self, mock_request):
        callback = []
        poller = AlertPoller(callback.append, frequency=1)

        for value in (None, Q_(0, "degC"), Q_(110, "degC")):
            mock_request.return_value = value
            poller.poll_once()

        assert callback == []

    @pytest.mark.parametrize("frequency", [0, -1])
    def test_rejects_non_positive_frequency(self, frequency):
        with pytest.raises(ValueError, match="greater than zero"):
            AlertPoller(lambda _: None, frequency=frequency)


def test_api_starts_and_stops_alert_polling():
    callback = lambda _: None

    with patch("src.api.alert_poller.start_polling_alerts", return_value=True) as start:
        assert api.start_polling_alerts(callback, frequency=2) is True
        start.assert_called_once_with(callback, 2)

    with patch("src.api.alert_poller.stop_polling_alerts", return_value=True) as stop:
        assert api.stop_polling_alerts() is True
        stop.assert_called_once_with()