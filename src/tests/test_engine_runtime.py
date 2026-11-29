from unittest.mock import patch

from src import api
from src.bc import bc
from src.bc.runtime_tracker import RuntimeTracker
from src.data.DataTypes import RunTime
from src.data.UnitSystem import metric

Q_ = metric.Quantity


@patch("src.bc.runtime_tracker.DBRepository.db_runtime_save_active")
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_read_active", return_value=None)
def test_first_positive_sample_starts_cycle(mock_read_active, mock_save):
    tracker = RuntimeTracker()

    tracker.sample(Q_(90, "second"), now=1000)

    assert tracker._active == {"started_at": 910.0, "duration": 90.0}
    mock_save.assert_called_once_with(910.0, 90.0)


@patch("src.bc.runtime_tracker.DBRepository.db_runtime_finalize")
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_save_active")
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_read_active", return_value=None)
def test_pid_decrease_finalizes_old_cycle_and_starts_new(
    mock_read_active, mock_save, mock_finalize
):
    tracker = RuntimeTracker()

    tracker.sample(Q_(100, "second"), now=1000)
    tracker.sample(Q_(20, "second"), now=1100)

    mock_finalize.assert_called_once_with(900.0, 100.0, 1100)
    assert tracker._active == {"started_at": 1080.0, "duration": 20.0}
    assert mock_save.call_count == 2


@patch("src.bc.runtime_tracker.DBRepository.db_runtime_finalize")
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_save_active")
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_read_active", return_value=None)
def test_zero_or_unavailable_finalizes_active_cycle(
    mock_read_active, mock_save, mock_finalize
):
    tracker = RuntimeTracker()
    tracker.sample(Q_(60, "second"), now=1000)

    tracker.sample(None, now=1060)
    tracker.sample(Q_(0, "second"), now=1070)

    mock_finalize.assert_called_once_with(940.0, 60.0, 1060)
    assert tracker._active is None


@patch("src.bc.runtime_tracker.DBRepository.db_runtime_prune_before")
@patch(
    "src.bc.runtime_tracker.DBRepository.db_runtime_read_completed_since",
    return_value=[
        {"started_at": 100.0, "ended_at": 200.0, "duration": 30.0},
        {"started_at": 300.0, "ended_at": 400.0, "duration": 45.0},
    ],
)
@patch("src.bc.runtime_tracker.DBRepository.db_runtime_read_active", return_value=None)
def test_last_week_total_sums_completed_cycles(
    mock_read_active, mock_read_completed, mock_prune
):
    tracker = RuntimeTracker()

    total = tracker.get_last_week(now=100000)

    mock_prune.assert_called_once_with(100000 - 7 * 24 * 60 * 60)
    mock_read_completed.assert_called_once_with(
        100000 - 7 * 24 * 60 * 60
    )
    assert total == Q_(75, "second")


@patch("src.bc.runtime_tracker.DBRepository.db_runtime_save_active")
@patch(
    "src.bc.runtime_tracker.DBRepository.db_runtime_read_active",
    return_value={"started_at": 850.0, "duration": 50.0},
)
def test_restores_active_cycle(mock_read_active, mock_save):
    tracker = RuntimeTracker()

    total = tracker.get_last_week(now=1000)

    assert mock_read_active.call_count == 1
    assert total.magnitude >= 50


@patch("src.bc.bc.runtime_tracker")
def test_backend_poll_samples_run_time(mock_tracker):
    with patch("src.bc.bc.request_instant", return_value=Q_(60, "second")) as request:
        result = bc.poll_engine_runtime()

    request.assert_called_once()
    assert isinstance(request.call_args.args[0], RunTime)
    mock_tracker.sample.assert_called_once_with(Q_(60, "second"))
    assert result == Q_(60, "second")


@patch("src.bc.bc.runtime_tracker")
def test_backend_finalize_uses_final_obd_sample(mock_tracker):
    with patch("src.bc.bc.request_instant", return_value=Q_(60, "second")) as request:
        mock_tracker.get_last_week.return_value = Q_(3600, "second")

        result = bc.finalize_engine_runtime()

    request.assert_called_once()
    assert isinstance(request.call_args.args[0], RunTime)
    mock_tracker.finalize.assert_called_once_with(Q_(60, "second"))
    assert result == Q_(3600, "second")


@patch("src.api.bc.get_engine_runtime_last_week", return_value=Q_(3600, "second"))
def test_api_returns_engine_runtime_total(mock_get_total):
    assert api.get_engine_runtime_last_week() == Q_(3600, "second")
    mock_get_total.assert_called_once_with()


@patch("src.api.bc.finalize_engine_runtime", return_value=Q_(3600, "second"))
def test_api_finalizes_engine_runtime(mock_finalize):
    assert api.finalize_engine_runtime() == Q_(3600, "second")
    mock_finalize.assert_called_once_with()
