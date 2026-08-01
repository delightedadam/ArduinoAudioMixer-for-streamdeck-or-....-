# Arduino Audio Mixer

Controls per-application volume on Windows using potentiometers and buttons wired to an Arduino.

## Requirements

```bash
pip install pyserial psutil pycaw comtypes
```

## Config

Edit the top of `arduino_audio_mixer.py`:

```python
PORT_COM = 'COM5'

SLIDER_MAPPING = {
    0: "msedge.exe",
    1: "mic",
    2: "focused_app",
    3: "spotify.exe",
    4: "discord.exe"
}
```

- app name → controls that app's volume
- `"mic"` → controls the microphone
- `"focused_app"` → follows whatever window is currently active

Arduino sends data as: `pot0|pot1|pot2|pot3|pot4|btn0|btn1|btn2|btn3|btn4`

## Run

```bash
python arduino_audio_mixer.py
```

## Run silently on startup

To run the script in the background with no console window, rename it to `arduino_audio_mixer.pyw` (it will then use `pythonw.exe` instead of `python.exe`).

To launch it automatically when Windows starts:

1. Press `Win + R`, type `shell:startup`, hit Enter — this opens your Startup folder.
2. Create a shortcut to `arduino_audio_mixer.pyw` inside that folder.

The script will now start automatically on login, with no visible window.
