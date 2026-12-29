#Lambda Physik LPX 200 Laser Controller

import argparse
import sys
from functools import partial

from PyQt6.QtWidgets import QApplication
from PyQt6.QtWidgets import QMainWindow
from PyQt6.QtWidgets import QWidget
from PyQt6.QtWidgets import QGridLayout
from PyQt6.QtWidgets import QTextEdit
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtWidgets import QVBoxLayout
from PyQt6.QtWidgets import QMessageBox

from laser import LaserError, open_laser
from mock_laser import MockLaser

# Commands that start laser emission or a gas routine need confirmation
CONFIRM_PREFIXES = ('OPMODE=ON', 'OPMODE=NEW FILL', 'OPMODE=FLUSH', 'OPMODE=PURGE', 'OPMODE=ENERGY CAL')

# Commands that take a number typed on the keypad
NUMERIC_COMMANDS = ('REPRATE=', 'HV=', 'EGY=', 'COUNTS=')

MODES = ['HV', 'EGY PGR', 'EGY NGR']
GAS_LINES = ['BUFFER', 'HALOGEN', 'INERT', 'RARE']
MENU_COUNT = 6

class View(QMainWindow):
    def __init__(self):
        super().__init__()
        # Set the main window's properties
        self.setWindowTitle('Lambda Physik')
        # Set the central widget
        self.generalLayout = QVBoxLayout()
        self._centralWidget = QWidget(self)
        self.setCentralWidget(self._centralWidget)
        self._centralWidget.setLayout(self.generalLayout)
        # Create the display and the buttons
        self.createDisplay()
        self.createButtons()
        
    def createButtons(self):
        """Create the buttons."""
        self.buttons = {}
        buttonsLayout = QGridLayout()
        # Button text | position on the QGridLayout
        buttons = {'RUN\nSTOP': (0, 0),'TRIG\nINT/EXT': (0, 1),'MODE': (0, 2),'REP\nRATE': (0, 3),'COUNTS\nSEL': (0, 4),'NEW\nFILL': (0, 5),'MENU\nSEL': (0, 6),'F1': (0, 7),'F6': (0, 8),
                   '7': (1, 0),'8': (1, 1),'9': (1, 2),'HV': (1, 3),'COUNTS\nRESET': (1, 4),'FLUSH\nLINE': (1, 5),'MENU\nRESET': (1, 6),'F2': (1, 7),'F7': (1, 8),
                   '4': (2, 0),'5': (2, 1),'6': (2, 2),'EGY': (2, 3),'EGY\nCAL': (2, 4),'PURGE\nLINE': (2, 5),'F3': (2, 7),'F8': (2, 8),
                   '1': (3, 0),'2': (3, 1),'3': (3, 2),'<-': (3, 3),'->': (3, 4),'PURGE\n(Reservoir)': (3, 5),'F4': (3, 7),'F9': (3, 8),
                   '0': (4, 0),'.': (4, 1),'CLEAR': (4, 2),'ENTER': (4, 3),'EXE': (4, 4),'BREAK': (4, 5),'F5': (4, 7),'F10': (4, 8)
                  }
        # Create the buttons and add them to the grid layout
        for btnText, pos in buttons.items():
            self.buttons[btnText] = QPushButton(btnText)
            self.buttons[btnText].setFixedSize(60, 60)
            buttonsLayout.addWidget(self.buttons[btnText], pos[0], pos[1])
        # Add buttonsLayout to the general layout
        self.generalLayout.addLayout(buttonsLayout)
        
    def createDisplay(self):
        """Create the display."""
        self.display = QTextEdit()
        self.display.setFixedHeight(70)
        self.display.setReadOnly(True)
        self.generalLayout.addWidget(self.display)

    def setDisplayText(self, text):
        """Set display's text."""
        self.display.setPlainText(text)

    def displayText(self):
        """Get display's text."""
        return self.display.toPlainText()

    def confirm(self, command):
        """Ask the operator to confirm a command. Defaults to No."""
        answer = QMessageBox.question(
            self, 'Confirm laser command',
            f'Send "{command}" to the laser?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes


class Control:
    """Turns key presses into laser commands.

    The command being built is kept in self.command, separate from the display,
    so replies and messages on the display can never be sent to the laser.
    """

    def __init__(self, view, laser):
        self.view = view
        self.laser = laser
        self.command = ''
        self.status = ''
        self.mode = 0
        self.line = 0
        self.menu = 1
        self.connectSignals()
        self.clear()

    # ---------- Display ----------
    def show(self, message=''):
        """Show the status line with the current command, or a message, below it."""
        self.view.setDisplayText(self.status + '\n' + (message or self.command))

    def setCommand(self, command, message=''):
        """Start a new command and refresh the laser status."""
        self.command = command
        self.status = self.statusLine()
        self.show(message)

    def clear(self):
        self.setCommand('')

    def statusLine(self):
        """Laser status shown on the first line of the display."""
        replies = {}
        try:
            for name in ('MODE', 'REPRATE', 'HV', 'EGY', 'PRESSURE', 'MENU'):
                replies[name] = self.laser.query(name + '?')
        except LaserError:
            pass  # stop at the first failure: each timeout freezes the window
        menu = replies.get('MENU', '').split()
        gas_mix = menu[2] if len(menu) >= 3 else '?'
        return "MODE : {}\t\t{} Hz  {} kV  {} mJ  {} mbar  {} ".format(
            *(replies.get(name, '?') for name in ('MODE', 'REPRATE', 'HV', 'EGY', 'PRESSURE')),
            gas_mix)

    # ---------- Keys ----------
    def pressKey(self, key):
        """Handle every key except ENTER, EXE, CLEAR and BREAK."""
        fixed_commands = {
            'REP\nRATE': 'REPRATE=',
            'HV': 'HV=',
            'EGY': 'EGY=',
            'COUNTS\nSEL': 'COUNTS=',
            'COUNTS\nRESET': 'COUNTS=0',
            'MENU\nRESET': 'MENU=RESET',
            'NEW\nFILL': 'OPMODE=NEW FILL',
            'EGY\nCAL': 'OPMODE=ENERGY CAL',
            'PURGE\n(Reservoir)': 'OPMODE=PURGE RESERVOIR',
        }
        if key in fixed_commands:
            self.setCommand(fixed_commands[key])
        elif key == 'RUN\nSTOP':
            self.toggleRun()
        elif key == 'TRIG\nINT/EXT':
            self.toggleTrigger()
        elif key == 'MODE':
            self.setCommand('MODE=' + MODES[self.mode])
        elif key == 'MENU\nSEL':
            self.setCommand(f'MENU={self.menu}')
        elif key == 'FLUSH\nLINE':
            self.setCommand(f'OPMODE=FLUSH {GAS_LINES[self.line]} LINE')
        elif key == 'PURGE\nLINE':
            self.setCommand(f'OPMODE=PURGE {GAS_LINES[self.line]} LINE')
        elif key == '->':
            self.moveSelection(1)
        elif key == '<-':
            self.moveSelection(-1)
        elif key in '0123456789.':
            self.typeDigit(key)
        else:
            self.setCommand('', f'{key} Button Not Configured')

    def toggleRun(self):
        """Offer ON only when the laser clearly reports OFF.

        If the state can't be read, or isn't recognized, the safe choice is OFF.
        """
        try:
            is_off = self.laser.query('OPMODE?').startswith('OFF')
        except LaserError:
            is_off = False
        self.setCommand('OPMODE=ON' if is_off else 'OPMODE=OFF')

    def toggleTrigger(self):
        try:
            trigger = self.laser.query('TRIGGER?')
        except LaserError:
            trigger = ''
        if trigger.startswith('INT'):
            self.setCommand('TRIGGER=EXT')
        elif trigger.startswith('EXT'):
            self.setCommand('TRIGGER=INT')
        else:
            self.setCommand('', "Can't read the trigger setting")

    def moveSelection(self, step):
        """Cursor keys: step through the options of the current command."""
        if self.command.startswith('MODE='):
            self.mode = (self.mode + step) % len(MODES)
            self.setCommand('MODE=' + MODES[self.mode])
        elif self.command.startswith('MENU=') and self.command != 'MENU=RESET':
            self.menu = (self.menu - 1 + step) % MENU_COUNT + 1
            self.setCommand(f'MENU={self.menu}')
        elif self.command.endswith(' LINE'):
            self.line = (self.line + step) % len(GAS_LINES)
            routine = 'FLUSH' if 'FLUSH' in self.command else 'PURGE'
            self.setCommand(f'OPMODE={routine} {GAS_LINES[self.line]} LINE')
        else:
            self.setCommand('', 'No menu selected')

    def typeDigit(self, digit):
        if self.command.startswith(NUMERIC_COMMANDS):
            self.command += digit
            self.show()
        else:
            self.show(self.command or 'Select REP RATE, HV, EGY or COUNTS first')

    def sendCommand(self):
        """ENTER/EXE: send the current command, if it is complete."""
        command = self.command
        if not command:
            return
        if command.startswith(NUMERIC_COMMANDS):
            try:
                float(command.split('=')[1])
            except ValueError:
                self.setCommand('', 'Enter a valid number')
                return
        if command.startswith(CONFIRM_PREFIXES) and not self.view.confirm(command):
            self.clear()
            return

        self.command = ''  # a second ENTER must not send it again
        try:
            reply = self.laser.query(command)
        except LaserError:
            # The laser may still have acted on the command
            reply = f'No valid reply to {command}. Check the laser before retrying.'
        self.setCommand('', reply)

    def connectSignals(self):
        """Connect signals and slots."""
        for btnText, btn in self.view.buttons.items():
            if btnText in {'ENTER', 'EXE'}:
                btn.clicked.connect(self.sendCommand)
            elif btnText in {'CLEAR', 'BREAK'}:
                btn.clicked.connect(self.clear)
            else:
                btn.clicked.connect(partial(self.pressKey, btnText))


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Remote keypad for the Lambda Physik LPX 200 laser')
    parser.add_argument('--port', default='ASRL4::INSTR', help='VISA resource name of the laser (default: %(default)s)')
    parser.add_argument('--mock', action='store_true', help='use a simulated laser instead of real hardware')
    args = parser.parse_args()

    laser = MockLaser() if args.mock else open_laser(args.port)

    # Create an instance of QApplication
    lpx200 = QApplication(sys.argv)
    # Show the keypad GUI
    view = View()
    if args.mock:
        view.setWindowTitle('Lambda Physik (SIMULATED)')
    view.show()
    view.controller = Control(view, laser)  # keep a reference so it isn't garbage-collected
    lpx200.aboutToQuit.connect(laser.close)
    sys.exit(lpx200.exec())

if __name__ == '__main__':
    main()
