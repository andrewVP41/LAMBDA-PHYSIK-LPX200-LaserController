"""Log Lambda Physik LPX 200 laser status to an HDF5 file.

Polls the laser every few seconds and stores each reading as a row in a
dataset.

Example usage:
    python LaserData.py --port ASRL4::INSTR --interval 5 --samples 120
"""

import argparse
import datetime
import time

import h5py

from laser import LaserError, open_laser

# Declare the fields to read from the laser, and used to name the columns in the HDF5 dataset.
FIELDS = [
    ('Timestamp', None),
    ('Operational Mode', 'OPMODE?'),
    ('Trigger', 'TRIGGER?'),
    ('Reprate (Hz)', 'REPRATE?'),
    ('Voltage (kV)', 'HV?'),
    ('Energy (mJ)', 'EGY?'),
    ('Mode', 'MODE?'),
    ('Pressure (mbar)', 'PRESSURE?'),
]
MENU_FIELDS = ['Gas Menu Number', 'Wavelength', 'Gas Mixture']
field_names = [field[0] for field in FIELDS]
COLUMNS = field_names + MENU_FIELDS

ERROR_REPLY = 'ERROR'


def comm_res(laser, command):
    """Send a query and return the reply, or ERROR_REPLY if there was none."""
    try:
        return laser.query(command)
    except LaserError:
        return ERROR_REPLY


def get_data(laser):
    """Read a row of laser status, in COLUMNS order."""
    row = [datetime.datetime.now().isoformat(timespec='seconds')]
    row += [comm_res(laser, field[1]) for field in FIELDS[1:]]

    menu = comm_res(laser, 'MENU?').split()
    if len(menu) == 3:
        row += menu
    else:
        row += [ERROR_REPLY] * len(MENU_FIELDS)
    return row


def log_data(laser, samples, interval_s, out_dir='.'):
    """Poll the laser and append rows to today's HDF5 file as they arrive."""
    start = datetime.datetime.now()
    path = f"{out_dir}/{start:%Y-%m-%d}.hdf5"
    name = f"{start:%H-%M-%S}"
    str_dt = h5py.string_dtype(encoding='utf-8')

    with h5py.File(path, 'a') as f:
        dset = f.create_dataset(name, shape=(0, len(COLUMNS)),
                                maxshape=(None, len(COLUMNS)), dtype=str_dt)
        dset.attrs['columns'] = COLUMNS
        dset.attrs['interval_s'] = interval_s

        try:
            for i in range(samples):
                row = get_data(laser)
                dset.resize(i + 1, axis=0)
                dset[i] = row
                f.flush()
                print(dict(zip(COLUMNS, row)))
                if i < samples - 1:
                    time.sleep(interval_s)
        except KeyboardInterrupt:
            print("Stopped by user")

        print(f"Saved {dset.shape[0]} rows to {path}:/{name}")
    return path, name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', default='ASRL4::INSTR', help='VISA resource name (default: ASRL4::INSTR)')
    parser.add_argument('--interval', type=float, default=5.0, help='seconds between readings (default: 5.0)')
    parser.add_argument('--samples', type=int, default=5, help='number of readings (default: 5)')
    args = parser.parse_args()

    laser = open_laser(args.port)
    try:
        log_data(laser, args.samples, args.interval)
    finally:
        laser.close()


if __name__ == '__main__':
    main()
