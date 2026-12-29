"""Serial communication with the Lambda Physik LPX 200.

Everything that talks to the laser goes through a Laser object, so the GUI and
the logger can be run against MockLaser (mock_laser.py) without hardware.
"""

import pyvisa


class LaserError(Exception):
    """The laser did not give a readable reply."""


class Laser:
    def __init__(self, instr):
        self.instr = instr

    def query(self, command):
        """Send a command and return the laser's reply as a string."""
        try:
            return self.instr.query(command).strip()
        except (pyvisa.errors.VisaIOError, UnicodeDecodeError) as err:
            print(f"Communication error on {command!r}: {err}")
            raise LaserError(command) from err

    def close(self):
        self.instr.close()


def open_laser(port):
    """Open the laser on a VISA serial port, e.g. ASRL4::INSTR."""
    rm = pyvisa.ResourceManager()
    print("Available resources:", rm.list_resources())
    instr = rm.open_resource(port)
    instr.write_termination = "\r"
    instr.read_termination = "\r"
    return Laser(instr)
