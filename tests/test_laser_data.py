import h5py

from LaserData import COLUMNS, log_data
from mock_laser import MockLaser


def read_rows(path, name):
    with h5py.File(path) as f:
        return f[name].asstr()[:].tolist()


def test_logs_one_row_per_sample(tmp_path):
    rows = read_rows(*log_data(MockLaser(), samples=3, interval_s=0, out_dir=tmp_path))
    assert len(rows) == 3
    assert dict(zip(COLUMNS, rows[0]))['Voltage (kV)'] == '20.0'


def test_failed_reading_is_marked_and_logging_continues(tmp_path):
    laser = MockLaser()
    laser.failing.update({'HV?', 'MENU?'})
    rows = read_rows(*log_data(laser, samples=2, interval_s=0, out_dir=tmp_path))
    assert len(rows) == 2
    row = dict(zip(COLUMNS, rows[0]))
    assert row['Voltage (kV)'] == 'ERROR'
    assert row['Gas Mixture'] == 'ERROR'
    assert row['Energy (mJ)'] == '300'
