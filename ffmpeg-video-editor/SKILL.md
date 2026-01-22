---
name: ffmpeg-video-editor
description: Professional video editing using FFmpeg and Python. Use when the user needs to edit videos, including trim/cut/concatenate, format conversion, audio manipulation (extract, replace, volume, background music), visual effects (speed, reverse, filters, color grading), text overlays (watermarks, subtitles, titles), compositing (picture-in-picture, split screen, chroma key), silence detection and removal, AI-assisted chapter generation for YouTube, thumbnail creation, and screen recording cleanup (mouse clicks, keyboard noise, cursor effects). Supports natural language commands, step-by-step previews, project state persistence, and YouTube-optimized exports.
---

# FFmpeg Video Editor

Professional video editing skill using FFmpeg with Python on Windows.

## Overview

This skill provides comprehensive video editing capabilities through FFmpeg, optimized for screen recordings and YouTube content creation. It supports natural language commands, maintains project state across operations, and generates YouTube-ready outputs with chapters, metadata, and thumbnails.

## Workflow

1. **Analyze** → Examine source video properties
2. **Preview** → Generate low-res 5-10s preview clips before applying changes
3. **Adjust** → Modify parameters based on preview feedback
4. **Render** → Process final output with optimized settings
5. **Export** → Generate metadata, chapters, and thumbnails

## Project State

Maintain project state across commands. Store in `project_state.json`:

```python
PROJECT_STATE = {
    "source_file": None,
    "output_dir": r"D:\Edited_Videos",
    "working_files": [],  # Intermediate files
    "operations_applied": [],
    "current_preview": None,
    "presets": {}
}
```

Load/save state between operations to allow sequential commands like "now add an intro" without re-specifying source.

## Core Operations

### 1. Video Analysis

Always analyze source first:

```python
import subprocess
import json

def analyze_video(input_path):
    """Extract video properties using ffprobe."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(result.stdout)
```

### 2. Silence Detection

Use smart defaults: -30dB threshold, 0.5s minimum duration.

```python
def detect_silences(input_path, threshold_db=-30, min_duration=0.5):
    """Detect silent segments. Returns list of (start, end) tuples."""
    cmd = [
        'ffmpeg', '-i', input_path, '-af',
        f'silencedetect=noise={threshold_db}dB:d={min_duration}',
        '-f', 'null', '-'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    # Parse stderr for silence_start/silence_end timestamps
    # Return structured silence report for user review
```

Generate silence report before trimming. Offer options:
- **Remove completely** (jump cuts)
- **Shorten to duration** (e.g., keep 0.3s for natural pacing)

### 3. Preview Generation

Generate low-res 5-10s preview clips:

```python
def generate_preview(input_path, start_time, duration=10, output_path=None):
    """Generate low-res preview clip."""
    if output_path is None:
        output_path = input_path.replace('.mp4', '_preview.mp4')
    cmd = [
        'ffmpeg', '-ss', str(start_time), '-i', input_path,
        '-t', str(duration), '-vf', 'scale=640:-2',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
        '-c:a', 'aac', '-b:a', '128k', '-y', output_path
    ]
    subprocess.run(cmd)
    return output_path
```

### 4. Chapter Generation (AI-Assisted)

Uses local Whisper (small/medium model) for transcription:

```python
# See scripts/transcribe_whisper.py for full implementation
# 1. Transcribe audio with Whisper
# 2. Pass transcript to Claude for chapter analysis
# 3. Request moderate density (5-10 chapters per 10 min)
# 4. Generate concise labels
```

Chapter prompt template for Claude:
```
Analyze this transcript and identify 5-10 logical chapter breaks for a {duration} minute video.
Return concise chapter labels (2-4 words each).
Format: timestamp|Chapter Title
Example: 00:00|Introduction
```

### 5. Screen Recording Cleanup

**Mouse click removal:**
```python
# Detect and remove brief audio spikes (< 100ms, > threshold)
'-af', 'highpass=f=200,lowpass=f=3000,dynaudnorm'
```

**Keyboard noise reduction:**
```python
'-af', 'afftdn=nf=-25:nt=w'  # FFT-based noise reduction
```

**Cursor highlighting:** See `scripts/cursor_highlight.py`

**Zoom/pan effects:** See `scripts/zoom_pan.py`

### 6. Intro/Outro & Overlays

**Concatenate intro/outro:**
```python
def add_intro_outro(main_video, intro=None, outro=None, output_path=None):
    """Concatenate intro, main content, and outro."""
    # Use ffmpeg concat demuxer or filter
    # See scripts/concat_videos.py
```

**Lower-third overlay:**
```python
def add_lower_third(input_path, text, duration=5, position='bottom'):
    """Add text overlay at bottom of frame."""
    # Use drawtext filter with fade in/out
```

### 7. YouTube Export

**Optimized encoding presets** (see `references/youtube_specs.md`):

```python
YOUTUBE_PRESETS = {
    '1080p': {
        'vcodec': 'libx264', 'preset': 'slow', 'crf': '18',
        'vf': 'scale=1920:1080', 'acodec': 'aac', 'ab': '192k'
    },
    '4k': {
        'vcodec': 'libx264', 'preset': 'slow', 'crf': '18',
        'vf': 'scale=3840:2160', 'acodec': 'aac', 'ab': '256k'
    },
    'shorts': {
        'vcodec': 'libx264', 'preset': 'slow', 'crf': '18',
        'vf': 'scale=1080:1920', 'acodec': 'aac', 'ab': '192k'
    }
}
```

**Output naming:** `{date}_{original_name}_final.mp4`

**Metadata file:** Generate `_metadata.txt` with:
- Suggested title
- Description with formatted timestamps
- Suggested tags
- Chapter list

### 8. Thumbnail Generation

```python
def extract_thumbnails(input_path, timestamps=None, count=5):
    """Extract key frames as potential thumbnails."""
    # Extract at specified timestamps or auto-detect scene changes
    # Scale to 1280x720 for YouTube
    # Optionally add text overlay
```

## Long Video Handling

For videos > 30 minutes:
- Process in chunks (10-15 min segments)
- Provide progress updates with estimated completion time
- Save partial progress on failure

```python
def process_long_video(input_path, operation, chunk_duration=600):
    """Process long videos in chunks with progress tracking."""
    # Split → Process chunks → Concatenate
    # Save checkpoint after each chunk
```

## Error Handling

**VFR (Variable Frame Rate) fix:**
```python
'-vsync', 'cfr', '-r', '30'  # Force constant frame rate
```

**Audio sync issues:**
```python
'-async', '1'  # Stretch/squeeze audio to sync
```

**Missing audio:**
```python
# Detect missing audio track, add silent track if needed
'-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo'
```

On failure: Save partial progress, generate diagnostic report, suggest common fixes (see `references/troubleshooting.md`).

## Presets

Save common operation combos:

```python
DEFAULT_PRESETS = {
    'youtube-ready': [
        'silence_trim', 'normalize_audio', 'chapter_detect',
        'youtube_encode', 'generate_metadata', 'extract_thumbnails'
    ],
    'quick-cleanup': [
        'silence_trim', 'normalize_audio', 'remove_clicks'
    ],
    'screen-recording-pro': [
        'remove_clicks', 'reduce_keyboard_noise', 'silence_trim',
        'add_intro', 'add_outro', 'chapter_detect', 'youtube_encode'
    ]
}
```

## Scripts Reference

| Script | Purpose |
|--------|---------|
| `scripts/analyze_video.py` | Extract video properties |
| `scripts/silence_detect.py` | Detect and report silences |
| `scripts/silence_remove.py` | Remove or shorten silences |
| `scripts/transcribe_whisper.py` | Local Whisper transcription |
| `scripts/generate_chapters.py` | AI-assisted chapter creation |
| `scripts/preview_generator.py` | Low-res preview clips |
| `scripts/youtube_export.py` | Optimized YouTube encoding |
| `scripts/thumbnail_generator.py` | Extract and enhance thumbnails |
| `scripts/audio_cleanup.py` | Click/noise removal |
| `scripts/cursor_highlight.py` | Add cursor effects |
| `scripts/zoom_pan.py` | Ken Burns style effects |
| `scripts/concat_videos.py` | Join intro/main/outro |
| `scripts/overlay_text.py` | Watermarks, lower-thirds |
| `scripts/project_manager.py` | State persistence |
| `scripts/long_video_processor.py` | Chunked processing |

## References

- `references/ffmpeg_commands.md` - Common FFmpeg flags and filters
- `references/youtube_specs.md` - YouTube encoding recommendations
- `references/troubleshooting.md` - Error solutions and fixes
