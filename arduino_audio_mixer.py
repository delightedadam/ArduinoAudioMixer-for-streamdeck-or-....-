import serial
import time
import os
import ctypes
import psutil
import subprocess
from pycaw.pycaw import AudioUtilities
from pycaw.utils import IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL

#CONFIGURATION (adapt it to you)
PORT_COM = 'COM5'
BAUD_RATE = 9600
INVERT_SLIDERS = False

# Slider mapping: index -> target application or special keyword
# "mic" controls the default microphone volume
# "focused_app" dynamically targets whatever app is currently focused,
# unless that app is already assigned to another slider
SLIDER_MAPPING = {
    0: "msedge.exe",
    1: "mic",
    2: "focused_app",
    3: "spotify.exe",
    4: "discord.exe"
}


def send_quick_mic_notification(title, message):
    """Display a short Windows balloon notification (used for mic mute status)."""
    code = (
        f'[void] [System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms"); '
        f'$objNotifyIcon = New-Object System.Windows.Forms.NotifyIcon; '
        f'$objNotifyIcon.Icon = [System.Drawing.SystemIcons]::Information; '
        f'$objNotifyIcon.BalloonTipIcon = "Info"; '
        f'$objNotifyIcon.BalloonTipText = "{message}"; '
        f'$objNotifyIcon.BalloonTipTitle = "{title}"; '
        f'$objNotifyIcon.Visible = $True; '
        f'$objNotifyIcon.ShowBalloonTip(500); '
        f'Start-Sleep -Milliseconds 500; '
        f'$objNotifyIcon.Dispose()'
    )
    subprocess.Popen(["powershell", "-Command", code], creationflags=subprocess.CREATE_NO_WINDOW)


def get_active_window_process_name():
    """Return the process name of the currently focused window, or None on failure."""
    try:
        pid = ctypes.c_ulong()
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value > 0:
            return psutil.Process(pid.value).name().lower()
    except Exception:
        return None
    return None


def set_volume(target, value_0_to_1023):
    """Set the volume of a target application, the microphone, or the focused app."""
    if INVERT_SLIDERS:
        volume_level = value_0_to_1023 / 1023.0
    else:
        volume_level = 1.0 - (value_0_to_1023 / 1023.0)

    if target == "mic":
        try:
            device_enumerator = AudioUtilities.GetDeviceEnumerator()
            mic_device = device_enumerator.GetDefaultAudioEndpoint(1, 1)
            interface = mic_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            mic_volume = cast(interface, POINTER(IAudioEndpointVolume))
            mic_volume.SetMasterVolumeLevelScalar(volume_level, None)
        except Exception:
            pass
        return

    # Dynamic focus-based targeting with conflict avoidance
    if target == "focused_app":
        current_app = get_active_window_process_name()
        if current_app:
            # Apps already assigned to a dedicated slider are excluded
            # so this slider never fights another one for control
            excluded_apps = {val.lower() for val in SLIDER_MAPPING.values() if val not in ["mic", "focused_app"]}

            if current_app in excluded_apps:
                return

            target = current_app
        else:
            return

    try:
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.Process and session.Process.name().lower() == target.lower():
                session.SimpleAudioVolume.SetMasterVolume(volume_level, None)
    except Exception:
        pass


def toggle_mic_mute():
    """Toggle the default microphone's mute state and show a notification."""
    try:
        device_enumerator = AudioUtilities.GetDeviceEnumerator()
        mic_device = device_enumerator.GetDefaultAudioEndpoint(1, 1)
        interface = mic_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        mic_volume = cast(interface, POINTER(IAudioEndpointVolume))
        current_mute = mic_volume.GetMute()
        new_mute = not current_mute
        mic_volume.SetMute(new_mute, None)

        status = "muted" if new_mute else "active"
        send_quick_mic_notification("Microphone", f"Microphone {status}")
        print(f"Microphone -> {status}")
    except Exception:
        pass


#SERIAL CONNECTION
try:
    arduino = serial.Serial(PORT_COM, BAUD_RATE, timeout=0.01)
    time.sleep(2)
    print(f"Connected on {PORT_COM}. Dynamic conflict handling enabled.")
except Exception as e:
    print(f"Connection error: {e}")
    exit()

last_btn_states = [0, 0, 0, 0, 0]

#MAIN LOOP
while True:
    try:
        if arduino.in_waiting > 0:
            raw_data = arduino.read(arduino.in_waiting).decode('utf-8', errors='ignore')
            lines = raw_data.split('\r\n')

            valid_data = None
            for l in reversed(lines):
                tokens = l.strip().split('|')
                if len(tokens) == 10:
                    valid_data = tokens
                    break

            if valid_data is None:
                continue

            # Update volumes from the 5 potentiometer readings
            for i in range(5):
                pot_val = int(valid_data[i])
                target_app = SLIDER_MAPPING.get(i)
                if target_app:
                    set_volume(target_app, pot_val)

            # Handle button presses (edge-triggered, only on press)
            current_btn_states = [int(valid_data[x]) for x in range(5, 10)]
            for i in range(5):
                if current_btn_states[i] == 1 and last_btn_states[i] == 0:
                    print(f"Button {i} pressed")

                    if i == 0:    # Open Edge
                        subprocess.Popen(["cmd", "/c", "start", "microsoft-edge:"])

                    elif i == 1:  # Toggle microphone mute
                        toggle_mic_mute()

                    elif i == 2:  # Launch Playnite
                        playnite_path = os.path.expandvars(r"%LOCALAPPDATA%\Playnite\Playnite.DesktopApp.exe")
                        if os.path.exists(playnite_path):
                            subprocess.Popen([playnite_path])

                    elif i == 3:  # Open Spotify
                        subprocess.Popen(["cmd", "/c", "start", "spotify:"])

                    elif i == 4:  # Launch Discord
                        discord_path = os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe")
                        if os.path.exists(discord_path):
                            subprocess.Popen([discord_path, "--processStart", "Discord.exe"])
                        else:
                            try:
                                os.startfile("discord.exe")
                            except Exception:
                                pass

            last_btn_states = current_btn_states

    except Exception:
        continue

    time.sleep(0.01)
