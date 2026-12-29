import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox

from LPX200 import Control, View
from mock_laser import MockLaser


@pytest.fixture(scope='session')
def app():
    return QApplication([])


@pytest.fixture
def laser():
    return MockLaser()


@pytest.fixture
def view(app):
    view = View()
    view.asked = []
    view.answer = True

    def confirm(command):  # stands in for the dialog
        view.asked.append(command)
        return view.answer

    view.confirm = confirm
    return view


@pytest.fixture
def control(view, laser):
    return Control(view, laser)


def press(control, *keys):
    for key in keys:
        control.view.buttons[key].click()


def sent(laser):
    """Commands sent to the laser, ignoring status queries."""
    return [command for command in laser.sent if not command.endswith('?')]


# ---------- RUN/STOP ----------
@pytest.mark.parametrize('state, expected', [
    ('OFF', 'OPMODE=ON'),
    ('ON', 'OPMODE=OFF'),
    ('something else', 'OPMODE=OFF'),
])
def test_run_stop_follows_laser_state(control, laser, state, expected):
    laser.state['OPMODE'] = state
    press(control, 'RUN\nSTOP')
    assert control.command == expected


def test_run_stop_offers_off_when_state_cannot_be_read(control, laser):
    laser.failing.add('OPMODE?')
    press(control, 'RUN\nSTOP')
    assert control.command == 'OPMODE=OFF'


def test_run_stop_offers_off_when_disconnected(control, laser):
    laser.disconnected = True
    press(control, 'RUN\nSTOP')
    assert control.command == 'OPMODE=OFF'


# ---------- Confirmation ----------
@pytest.mark.parametrize('key', [
    'RUN\nSTOP', 'NEW\nFILL', 'FLUSH\nLINE', 'PURGE\nLINE', 'PURGE\n(Reservoir)', 'EGY\nCAL',
])
def test_hazardous_command_is_not_sent_without_confirmation(control, laser, view, key):
    view.answer = False
    press(control, key, 'ENTER')
    assert len(view.asked) == 1
    assert sent(laser) == []


@pytest.mark.parametrize('button, expected', [
    (QMessageBox.StandardButton.Yes, True),
    (QMessageBox.StandardButton.No, False),
])
def test_confirmation_dialog(app, monkeypatch, button, expected):
    calls = []

    def question(*args):
        calls.append(args)
        return button

    monkeypatch.setattr(QMessageBox, 'question', question)
    assert View().confirm('OPMODE=ON') is expected
    assert calls[0][-1] == QMessageBox.StandardButton.No  # default button


def test_stopping_needs_no_confirmation(control, laser, view):
    laser.state['OPMODE'] = 'ON'
    press(control, 'RUN\nSTOP', 'ENTER')
    assert view.asked == []
    assert laser.state['OPMODE'] == 'OFF'


# ---------- Only real commands are sent ----------
@pytest.mark.parametrize('keys', [
    ['ENTER'],
    ['->', 'ENTER'],                      # "No menu selected"
    ['F1', 'ENTER'],                      # "F1 Button Not Configured"
    ['5', 'ENTER'],
    ['REP\nRATE', 'ENTER'],               # no number typed
    ['HV', '1', '.', '.', 'ENTER'],       # not a number
])
def test_nothing_is_sent(control, laser, keys):
    press(control, *keys)
    assert sent(laser) == []


def test_enter_twice_sends_once(control, laser):
    press(control, 'REP\nRATE', '2', '5', 'ENTER', 'ENTER')
    assert sent(laser) == ['REPRATE=25']


def test_digits_do_not_change_a_non_numeric_command(control):
    press(control, 'NEW\nFILL', '5')
    assert control.command == 'OPMODE=NEW FILL'


@pytest.mark.parametrize('arrow', ['->', '<-'])
def test_arrow_after_a_reply_does_not_crash(control, arrow):
    press(control, 'REP\nRATE', '5', 'ENTER')
    control.pressKey(arrow)
    assert 'No menu selected' in control.view.displayText()


def test_lost_reply_is_reported_and_not_resent(control, laser):
    laser.failing.add('HV=20')
    press(control, 'HV', '2', '0', 'ENTER', 'ENTER')
    assert sent(laser) == ['HV=20']
    assert 'No valid reply' in control.view.displayText()


# ---------- Selections ----------
def test_arrows_cycle_and_wrap(control):
    press(control, 'MODE', '->')
    assert control.command == 'MODE=EGY PGR'
    press(control, '<-', '<-')
    assert control.command == 'MODE=EGY NGR'
    press(control, 'MENU\nSEL', '<-')
    assert control.command == 'MENU=6'
    press(control, '->')
    assert control.command == 'MENU=1'
    press(control, 'FLUSH\nLINE', '->')
    assert control.command == 'OPMODE=FLUSH HALOGEN LINE'


def test_trigger_toggles_and_is_left_alone_when_unreadable(control, laser):
    press(control, 'TRIG\nINT/EXT')
    assert control.command == 'TRIGGER=INT'
    laser.failing.add('TRIGGER?')
    press(control, 'TRIG\nINT/EXT')
    assert control.command == ''
