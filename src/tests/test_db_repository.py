import threading
from unittest.mock import patch

from src import api
from src.data.DataTypes import Speed
from src.data.UnitSystem import metric
from src.repository import DBRepository

Q_ = metric.Quantity


def test_engine_runtime_persists_active_and_completed_cycles(tmp_path):
    database_path = tmp_path / "runtime.db"
    assert DBRepository.db_open(str(database_path))

    try:
        assert DBRepository.db_runtime_save_active(100.0, 42.0)
        assert DBRepository.db_runtime_read_active() == {
            "started_at": 100.0,
            "duration": 42.0,
        }

        assert DBRepository.db_runtime_finalize(100.0, 60.0, 160.0)
        assert DBRepository.db_runtime_read_active() is None
        assert DBRepository.db_runtime_read_completed_since(0.0) == [{
            "started_at": 100.0,
            "ended_at": 160.0,
            "duration": 60.0,
        }]
    finally:
        DBRepository.db_close()


def test_engine_runtime_prunes_before_cutoff_but_keeps_boundary(tmp_path):
    database_path = tmp_path / "runtime.db"
    assert DBRepository.db_open(str(database_path))

    try:
        assert DBRepository.db_runtime_finalize(90.0, 10.0, 100.0)
        assert DBRepository.db_runtime_finalize(100.0, 20.0, 120.0)
        assert DBRepository.db_runtime_finalize(130.0, 30.0, 160.0)

        assert DBRepository.db_runtime_prune_before(120.0)
        cycles = DBRepository.db_runtime_read_completed_since(120.0)
        assert cycles == [
            {
                "started_at": 100.0,
                "ended_at": 120.0,
                "duration": 20.0,
            },
            {
                "started_at": 130.0,
                "ended_at": 160.0,
                "duration": 30.0,
            },
        ]
    finally:
        DBRepository.db_close()


# TODO: Rewrite without pollers
# def test_historical_api_reads_persisted_values(tmp_path):
#     database_path = tmp_path / "history.db"
#     assert api.db_open(str(database_path))
#
#     try:
#         speed = Speed()
#         poll_completed = threading.Event()
#         poller = Poller(speed, 0.01, True, poll_completed.set)
#         with patch("src.bc.poller.bc.request_instant", return_value=Q_(42, "kilometer / hour")):
#             poller.start()
#             try:
#                 assert poll_completed.wait(timeout=1)
#             finally:
#                 poller.stop()
#
#         history = api.request_historical(speed, Q_(10, "second"), 1)
#
#         assert len(history) == 1
#         assert history[0].magnitude == 42
#     finally:
#         api.db_close()
