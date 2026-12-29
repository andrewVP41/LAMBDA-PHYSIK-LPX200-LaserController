"""Simulated LPX 200, for tests and for running the GUI without a laser.

It covers only the commands this app sends. Reply formats are inferred from how
the app parses them, not recorded from a real laser.
"""

from laser import LaserError


class MockLaser:
    def __init__(self):
        self.state = {
            'OPMODE': 'OFF', 'TRIGGER': 'EXT', 'MODE': 'HV', 'REPRATE': '10',
            'HV': '20.0', 'EGY': '300', 'COUNTS': '0', 'PRESSURE': '3000',
            'MENU': '1 248 KrF',
        }
        self.sent = []             # every command received, in order
        self.failing = set()       # commands that should time out
        self.disconnected = False  # when True, every command times out

    def query(self, command):
        self.sent.append(command)
        if self.disconnected or command in self.failing:
            raise LaserError(command)
        if command.endswith('?'):
            if command[:-1] not in self.state:
                raise LaserError(command)
            return self.state[command[:-1]]

        name, _, value = command.partition('=')
        if name not in self.state:
            raise LaserError(command)
        if name == 'MENU':
            if value.isdigit():
                self.state['MENU'] = f'{value} 248 KrF'
        else:
            self.state[name] = value
        return 'OK'

    def close(self):
        pass
