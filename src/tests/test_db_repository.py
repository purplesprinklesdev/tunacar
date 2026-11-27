import threading
from unittest.mock import patch

from src import api
from src.data.DataTypes import Speed
from src.data.UnitSystem import metric

Q_ = metric.Quantity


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
