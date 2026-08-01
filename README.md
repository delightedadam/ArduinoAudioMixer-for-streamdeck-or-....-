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
