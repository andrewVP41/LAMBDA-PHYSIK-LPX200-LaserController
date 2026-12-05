# LPX 200 Laser Controller

Desktop app that replaces the handheld keypad of a Lambda Physik LPX 200 excimer laser, so researchers can operate, monitor and log the laser from a PC.

Built during my summer 2021 internship at [M3-Learning](https://m3-learning.com/), where the laser is used for [materials research, e.g. pulsed laser deposition of thin films]. [One sentence on impact, e.g. "Researchers no longer had to stand at the laser to change settings, and every run's operating data was logged automatically."]

<!-- Check this is a screenshot of YOUR app, not the vendor's keypad photo. If it isn't, take a new screenshot. -->
![LPX200 controller GUI](https://user-images.githubusercontent.com/61993180/186219386-27f01959-3cd1-4588-ac4d-2ede5d3dc2b3.png)

## The problem

The LPX 200 is normally operated from a wired handheld keypad. It works, but it ties the operator to the laser, there's no record of how the laser behaved during an experiment, and laser status can't be correlated with experimental results afterwards.

## What I built

- **`LPX200.py`: keypad replacement GUI (PyQt5).** It reproduces the keypad's controls (run/stop, trigger, running mode, rep rate, voltage, energy, counters, gas menus and gas routines) and shows live status: operating mode, rep rate, voltage, beam energy, tube pressure and gas mix.
- **`LaserData.py`: data logger.** It polls the laser at a set interval and appends each reading to an HDF5 file, one dataset per run, so the data lines up with experiments and loads straight into Python or MATLAB.

## How it works

```
 PyQt5 GUI (View) ──button presses──▶ Control ──command strings──▶ PyVISA ──RS-232──▶ LPX 200
       ▲                                                                                │
       └──────────────────────────── status replies ◀──────────────────────────────────┘
```

- **Protocol.** The laser accepts ASCII commands over serial, terminated by `\r`. Setters look like `REPRATE=25` or `MODE=EGY PGR`, and queries like `HV?` or `PRESSURE?`. The GUI builds the command string as keys are pressed, shows it on the display line, and sends it on ENTER/EXE.
- **Structure.** UI (`View`), command logic (`Control`) and serial I/O (`commRes`) are kept separate, so the protocol logic can be tested without hardware.
- **Safety.** Commands that start laser emission or a gas routine (`OPMODE=ON`, `NEW FILL`, `FLUSH`, `PURGE`, `ENERGY CAL`) need a confirmation dialog. Serial errors are caught and shown instead of crashing the app.
- **Logging.** Rows are flushed to disk as they're read, so a crash or Ctrl+C keeps the data collected so far.

| Keypad key | Command sent |
|---|---|
| RUN/STOP | `OPMODE=ON` / `OPMODE=OFF` (toggles from current state) |
| TRIGGER | `TRIGGER=INT` / `TRIGGER=EXT` |
| MODE | `MODE=HV` / `EGY PGR` / `EGY NGR` (cursor keys cycle) |
| REPRATE / HV / EGY | `REPRATE=<Hz>` / `HV=<kV>` / `EGY=<mJ>` |
| COUNTS SEL / RESET | `COUNTS=` / `COUNTS=0` |
| MENU SEL / RESET | `MENU=<n>` / `MENU=RESET` |
| GAS keys | `OPMODE=NEW FILL`, `FLUSH <line> LINE`, `PURGE <line> LINE`, `PURGE RESERVOIR` |
| EGY CAL | `OPMODE=ENERGY CAL` |

## Running it

```bash
pip install pyqt5 pyvisa h5py
python LPX200.py --port ASRL4::INSTR                          # GUI
python LaserData.py --port ASRL4::INSTR --interval 5 --samples 120   # log 10 minutes
```

`--port` is the VISA resource name of the serial port. Both scripts print the available resources at startup.

> ⚠️ This software controls a Class 4 laser and its gas system. Use it only with the laser's own interlocks in place, and only if you're trained to operate the laser.

## What I'd do next

- A mock instrument and automated tests, so the GUI can be developed and tested without the laser
- Polling status on a background thread, so the GUI never waits on the serial port
- Packaging (`pyproject.toml`) with pinned dependencies
