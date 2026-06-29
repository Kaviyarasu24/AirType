# AirType

AirType is a lightweight, highly responsive Windows desktop application that brings hands-free dictation to any input control. It monitors system-wide focus, displays a sleek, translucent floating microphone button near the active text field, records your voice, translates it via Google Cloud Speech-to-Text, and types the recognized text directly into the control.

---

## Features

- **System-Wide Focus Tracking:** Leverages Windows UI Automation via COM APIs (`CUIAutomation`) to pinpoint editable inputs (text fields, document areas, combo boxes, pane edit regions) and track their screen coordinates in real time.
- **Dynamic Floating Overlay:** A customizable, translucent microphone widget that snaps to the side of the active input. Supports drag-and-drop repositioning, micro-animations, and visual status states (idle, recording, processing, error).
- **Dual Recognition Modes:**
  - **Live Streaming Mode (Recommended):** Streams audio chunks in real time, displaying interim/live transcription previews as a tooltip, and instantly typing the finished dictation when you finish speaking. (Requires Google Cloud credentials).
  - **Single Utterance / Fallback Mode:** Records your voice locally and performs batch transcription. If no Google credentials are set, it automatically falls back to offline/free Speech-to-Text using the `speech_recognition` Web API engine.
- **Reliable Text Injection:** Injects transcribed text by simulating keyboard keystrokes in small chunks. This provides maximum compatibility with Windows applications without relying on the clipboard.
- **System Tray Control:** Runs unobtrusively in the tray, allowing you to access configuration, hide/show the widget, and safely terminate the application.
- **Extensive Customization:** Includes a multi-option Settings panel for choosing input hardware, hotkeys, speech languages, and polling configurations.

---

## Repository Structure

```
AirFlow/
├── assets/                  # Application branding assets (e.g., icons)
├── config/                  # Local configuration templates
│   └── settings.json        # Template configuration file
├── core/                    # Core business logic and system drivers
│   ├── app_controller.py    # Main controller coordinating audio, UI, focus, and engines
│   ├── config_manager.py    # Handler for user preferences and path setups
│   ├── focus_detector.py    # COM automation driver tracking active inputs
│   ├── global_mouse.py      # Low-level Windows hooks for global clicks
│   ├── hotkeys.py           # Global hotkey hook engine
│   ├── logging_setup.py     # Rotating log files configurator
│   ├── recorder.py          # PyAudio/sounddevice integration for raw audio recording
│   ├── speech_engine.py     # Google Cloud & SpeechRecognition wrappers
│   └── text_injector.py     # Simulated keyboard injection engine
├── ui/                      # PyQt6 Graphical User Interface components
│   ├── floating_mic.py      # Translucent floating microphone and tooltip widget
│   └── settings_window.py   # App settings configuration dialog
├── build.ps1                # Powershell script for executable building
├── main.py                  # PyQt application entrypoint
└── requirements.txt         # Project dependencies
```

---

## Requirements

- **Operating System:** Windows 10 or later
- **Python Version:** Python 3.12+
- **Audio Inputs:** Working microphone or audio capture interface
- **Google Cloud Service Credentials:** (Optional but highly recommended) A service account private key JSON file with permission to access the Google Cloud Speech-to-Text API.

---

## Installation

1. **Clone the Repository:**
   ```powershell
   git clone https://github.com/your-username/AirFlow.git
   cd AirFlow
   ```

2. **Set Up a Virtual Environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

> [!NOTE]  
> The application uses `sounddevice` and `pyaudio` for raw audio capture. On Windows, the pre-built wheels of these packages package all required PortAudio binaries automatically.

---

## Usage

1. **Launch the Application:**
   Run the following command in your terminal:
   ```powershell
   python main.py
   ```
   An icon will appear in your system tray, indicating that AirType is running.

2. **Using Dictation:**
   - Click inside any text box (e.g., Notepad, a browser input, Slack, Discord).
   - The floating microphone button will fade in next to your active cursor/input control.
   - Press the global toggle hotkey (default is <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>Space</kbd>) or click the microphone button directly.
   - The button will pulse to show it is recording.
   - Speak your message. If streaming mode is enabled, you will see a live preview tooltip below the mic.
   - Press the hotkey again (or click the button) to end recording.
   - The engine processes the sound, and the text is typed directly into the active field.

---

## Configuration

Settings are stored locally in `%APPDATA%\AirType\config\settings.json`.

### Settings Reference

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `credentials_file` | `string` | `""` | Filepath to your Google Cloud JSON service account key. |
| `use_streaming_recognition` | `boolean` | `true` | Enables streaming Google Cloud Speech-to-Text for real-time dictation. |
| `microphone_name` | `string` | `""` | Name of the preferred microphone hardware. |
| `preferred_input_device_index`| `integer` | `null` | Index of the selected hardware input device. |
| `language_code` | `string` | `"en-US"` | BCP-47 language tag for transcription (e.g., `"es-ES"`, `"fr-FR"`). |
| `hotkey` | `string` | `"ctrl+alt+space"`| System-wide keyboard shortcut to toggle dictation. |
| `enable_floating_icon` | `boolean` | `true` | Toggles whether the floating overlay icon is shown next to inputs. |
| `focus_poll_interval_ms` | `integer` | `75` | How often (in ms) the automation engine checks for focused text fields. |
| `sample_rate` | `integer` | `16000` | Audio recording rate in Hz. Google Cloud recommends `16000` or `8000`. |
| `recording_channels` | `integer` | `1` | Audio recording channels (Mono `1` is recommended). |
| `startup_with_windows` | `boolean` | `false` | Enables launch on Windows system startup. |
| `logs_dir` | `string` | `""` | Path to save rotating logs (defaults to `%APPDATA%\AirType\logs`). |

---

## Logs & Troubleshooting

- **Logs Location:** Application events and warnings are stored in `%APPDATA%\AirType\logs\airtype.log`.
- **Google Cloud API Issues:** Ensure that the Google Speech-to-Text API is enabled in your Google Cloud Console project and that your credentials file is valid.
- **Audio Device Failures:** Verify that your system's default recording device is enabled. You can adjust the sample rate or switch input device indexes via the Settings window in the tray menu.

---

## Packaging

To compile a standalone, windowed Windows application executable:

1. Run the included PowerShell build script:
   ```powershell
   .\build.ps1
   ```
2. Once compilation finishes, you can find the packaged program inside the `dist/` directory as `AirType.exe`.
