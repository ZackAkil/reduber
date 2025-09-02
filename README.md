# Video Redubbing Tool

A Python script that replaces the voice in videos using Google Cloud Text-to-Speech services, including the latest Chirp3-HD voices. Automatically transcribe and redub videos in different voices and languages.

## Features

- Replace video audio with synthesized speech from Google Cloud TTS
- Support for Chirp3-HD voices - Google's latest TTS technology
- Auto-transcribe original video audio using Speech-to-Text API
- Support for 100+ voices and languages
- Handles long videos with automatic chunking
- Adjustable speaking rate and pitch
- Support for custom text or text files
- Automatic audio/video synchronization

## Prerequisites

- Python 3.7+
- Google Cloud account with default credentials configured (`gcloud auth application-default login`)
- Google Cloud Text-to-Speech API enabled
- Google Cloud Speech-to-Text API enabled (for auto-transcribe feature)
- FFmpeg installed on your system

## Installation

1. Install dependencies:
```bash
pip3 install -r requirements.txt
```

2. Ensure you're authenticated with Google Cloud:
```bash
gcloud auth application-default login
```

## Quick Start

### Using Chirp3-HD Voices (Latest)
```bash
# US female voice - Chirp3-HD
python3 redub.py input.mp4 output.mp4 --auto-transcribe --voice "en-US-Chirp3-HD-Aoede"

# US male voice - Chirp3-HD  
python3 redub.py input.mp4 output.mp4 --auto-transcribe --voice "en-US-Chirp3-HD-Fenrir"

# British male voice - Chirp3-HD
python3 redub.py input.mp4 output.mp4 --auto-transcribe --voice "en-GB-Chirp3-HD-Fenrir" --language "en-GB"

# British female voice - Chirp3-HD
python3 redub.py input.mp4 output.mp4 --auto-transcribe --voice "en-GB-Chirp3-HD-Aoede" --language "en-GB"
```

### Try Different Chirp3-HD Voices
```bash
# Female voice - Himalia
python3 redub.py input.mp4 output.mp4 --text "Your text" --voice "en-US-Chirp3-HD-Himalia"

# Male voice - Oberon
python3 redub.py input.mp4 output.mp4 --text "Your text" --voice "en-US-Chirp3-HD-Oberon"

# Female voice - Elara
python3 redub.py input.mp4 output.mp4 --text "Your text" --voice "en-US-Chirp3-HD-Elara"
```

## Usage

### Basic redubbing with custom text:
```bash
python3 redub.py input.mp4 output.mp4 --text "Your new narration text here"
```

### Redub with text from file:
```bash
python3 redub.py input.mp4 output.mp4 --text-file script.txt
```

### Auto-transcribe and redub with new voice:
```bash
python3 redub.py input.mp4 output.mp4 --auto-transcribe --voice "en-US-Neural2-D"
```

### List available voices:
```bash
python3 redub.py --list-voices
```

### Advanced options:
```bash
python3 redub.py input.mp4 output.mp4 \
  --text "Your text" \
  --voice "en-US-Neural2-C" \
  --language "en-US" \
  --speaking-rate 1.2 \
  --pitch 2.0
```

## Voice Options

### Chirp3-HD Voices (December 2024)

Chirp3-HD voices are Google's latest text-to-speech technology, offering natural-sounding speech synthesis in multiple languages.

#### Chirp3-HD English Voices

**English (US)**
- `en-US-Chirp3-HD-Aoede` - Female voice
- `en-US-Chirp3-HD-Autonoe` - Female voice  
- `en-US-Chirp3-HD-Callirrhoe` - Female voice
- `en-US-Chirp3-HD-Charon` - Male voice
- `en-US-Chirp3-HD-Despina` - Female voice
- `en-US-Chirp3-HD-Elara` - Female voice
- `en-US-Chirp3-HD-Fenrir` - Male voice
- `en-US-Chirp3-HD-Himalia` - Female voice
- `en-US-Chirp3-HD-Janus` - Male voice
- `en-US-Chirp3-HD-Oberon` - Male voice

**English (UK)**
- `en-GB-Chirp3-HD-Fenrir` - Male voice
- `en-GB-Chirp3-HD-Aoede` - Female voice
- `en-GB-Chirp3-HD-Oberon` - Male voice

### Other Voice Options

#### Studio Voices
- `en-US-Studio-O` - Female voice
- `en-US-Studio-Q` - Male voice
- `en-GB-Studio-B` - Male voice
- `en-GB-Studio-C` - Female voice

#### News Voices
- `en-US-News-K`, `en-US-News-L`, `en-US-News-N`
- `en-GB-News-G` through `en-GB-News-M`

### Notes:
- Chirp3-HD are Google's latest voices (December 2024)
- Studio and News voices are also available
- Chirp3-HD voices may have slightly higher latency
- Different voices have different characteristics

Use `python3 redub.py --list-voices` to see all available voices for any language.

## Parameters

- `--text`: Direct text input for redubbing
- `--text-file`: Path to text file containing script
- `--auto-transcribe`: Automatically transcribe original audio and redub
- `--voice`: Voice name (default: en-US-Neural2-C)
- `--language`: Language code (default: en-US)
- `--speaking-rate`: Speed of speech, 0.25 to 4.0 (default: 1.0)
- `--pitch`: Voice pitch, -20.0 to 20.0 (default: 0.0)

## Examples

See `example_usage.py` for programmatic usage examples.

## Testing

Run the test script:
```bash
./test_redub.sh
```

## Technical Details

### How it Works
1. **Transcription**: For videos longer than 1 minute, audio is chunked into 55-second segments for transcription
2. **Synthesis**: Text over 5000 bytes is automatically split into chunks for TTS processing
3. **Synchronization**: Audio is automatically padded or trimmed to match video duration
4. **Output**: Videos are encoded with H.264 codec and AAC audio for maximum compatibility

### Limitations
- Speech-to-Text API: 60-second limit per request (handled automatically via chunking)
- Text-to-Speech API: 5000-byte limit per request (handled automatically via chunking)
- Requires active internet connection for Google Cloud APIs

### Notes
- No API keys needed - uses Google Cloud default credentials
- Supports all common video formats (mp4, avi, mov, mkv, etc.)
- Temporary files are automatically cleaned up