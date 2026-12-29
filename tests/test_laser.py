import pytest
import pyvisa

from laser import Laser, LaserError


class FakeInstrument:
    def __init__(self, reply):
        self.reply = reply

    def query(self, command):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_reply_is_stripped():
    assert Laser(FakeInstrument(' ON \n')).query('OPMODE?') == 'ON'


def test_timeout_becomes_laser_error():
    timeout = pyvisa.errors.VisaIOError(pyvisa.constants.StatusCode.error_timeout)
    with pytest.raises(LaserError):
        Laser(FakeInstrument(timeout)).query('OPMODE?')
