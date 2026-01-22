# FFmpeg Troubleshooting Guide

Common errors and solutions for video processing issues.

## Video Issues

### Variable Frame Rate (VFR)

**Symptom:** Audio/video sync drift, jerky playback, encoding errors.

**Cause:** Screen recordings often have variable frame rate.

**Solution:** Force constant frame rate:
```bash
ffmpeg -i input.mp4 -vsync cfr -r 30 -c:v libx264 -c:a aac output.mp4
```

Or use video filter:
```bash
ffmpeg -i input.mp4 -vf "fps=30" -c:v libx264 -c:a aac output.mp4
```

### Audio/Video Sync Issues

**Symptom:** Audio plays before/after video, gradually drifts.

**Solutions:**

1. **Re-encode with async:**
```bash
ffmpeg -i input.mp4 -async 1 -c:v libx264 -c:a aac output.mp4
```

2. **Manual audio delay:**
```bash
# Delay audio by 0.5 seconds
ffmpeg -i input.mp4 -itsoffset 0.5 -i input.mp4 -map 0:v -map 1:a -c copy output.mp4
```

3. **Fix with timestamp reset:**
```bash
ffmpeg -fflags +genpts -i input.mp4 -c:v libx264 -c:a aac output.mp4
```

### Codec Not Found

**Error:** `Unknown encoder 'libx264'`

**Solution:** Install FFmpeg with proper codecs:
```bash
# Windows: Download full build from gyan.dev or BtbN
# Verify: ffmpeg -encoders | findstr x264
```

### Green/Corrupt Frames

**Symptom:** Green frames, blocky artifacts, visual corruption.

**Solutions:**

1. **Force keyframe at cut point:**
```bash
ffmpeg -ss 00:01:00 -i input.mp4 -c:v libx264 -force_key_frames "expr:gte(t,0)" output.mp4
```

2. **Decode before seek (slower but accurate):**
```bash
ffmpeg -i input.mp4 -ss 00:01:00 -c:v libx264 output.mp4
# Note: -ss AFTER -i decodes then seeks
```

### Wrong Aspect Ratio

**Symptom:** Video appears stretched or squished.

**Solution:** Set correct SAR/DAR:
```bash
ffmpeg -i input.mp4 -vf "setsar=1:1" -c:v libx264 output.mp4
```

Or force aspect:
```bash
ffmpeg -i input.mp4 -aspect 16:9 -c:v libx264 output.mp4
```

## Audio Issues

### Missing Audio Track

**Symptom:** No audio in output, "Stream map '0:a' matches no streams" error.

**Detection:**
```bash
ffprobe -v error -select_streams a -show_entries stream=codec_name input.mp4
```

**Solution:** Add silent audio track:
```bash
ffmpeg -i input.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -shortest \
  -c:v copy -c:a aac output.mp4
```

### Audio Clipping/Distortion

**Symptom:** Crackling, distortion at loud parts.

**Solution:** Normalize and limit:
```bash
ffmpeg -i input.mp4 -af "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95" \
  -c:v copy -c:a aac output.mp4
```

### Wrong Sample Rate

**Error:** Sample rate incompatibility warnings.

**Solution:** Resample audio:
```bash
ffmpeg -i input.mp4 -ar 48000 -c:v copy -c:a aac output.mp4
```

### Mono to Stereo

**Solution:**
```bash
ffmpeg -i input.mp4 -af "pan=stereo|c0=c0|c1=c0" -c:v copy output.mp4
```

## Encoding Issues

### Output File Size Too Large

**Solutions:**

1. **Increase CRF (lower quality):**
```bash
-crf 23  # Instead of -crf 18
```

2. **Use two-pass encoding for target size:**
```bash
# Calculate bitrate: (target_size_MB * 8192) / duration_seconds = kbps
ffmpeg -i input.mp4 -c:v libx264 -b:v 2000k -pass 1 -f null NUL
ffmpeg -i input.mp4 -c:v libx264 -b:v 2000k -pass 2 output.mp4
```

3. **Lower resolution:**
```bash
-vf "scale=1280:720"
```

### Encoding Too Slow

**Solutions:**

1. **Use faster preset:**
```bash
-preset fast    # Instead of -preset slow
-preset ultrafast  # For previews
```

2. **Use hardware encoding (NVIDIA):**
```bash
-c:v h264_nvenc -preset p4 -cq 23
```

3. **Reduce complexity:**
```bash
-tune fastdecode
```

### Out of Memory

**Symptom:** FFmpeg crashes on large files.

**Solutions:**

1. **Limit threads:**
```bash
-threads 4
```

2. **Process in segments:**
```bash
# Split into chunks, process, concatenate
ffmpeg -i input.mp4 -ss 0 -t 600 -c copy chunk1.mp4
ffmpeg -i input.mp4 -ss 600 -t 600 -c copy chunk2.mp4
# Process each chunk, then concatenate
```

3. **Use stream copy where possible:**
```bash
-c:v copy -c:a copy  # No re-encoding = no memory for decode/encode
```

## Format Issues

### Container Not Supported

**Error:** Format not recognized or unsupported muxer.

**Solution:** Convert to standard format first:
```bash
ffmpeg -i input.weird -c:v libx264 -c:a aac output.mp4
```

### Incompatible Streams for Concat

**Error:** "Input streams have incompatible parameters"

**Solution:** Re-encode all inputs to same specs:
```bash
# Normalize all clips first
for file in *.mp4; do
  ffmpeg -i "$file" -c:v libx264 -crf 18 -vf "scale=1920:1080,fps=30" \
    -c:a aac -ar 48000 -ac 2 "normalized_$file"
done
# Then concatenate
```

### MOV/MP4 Atom Issues

**Error:** "moov atom not found" or file won't stream.

**Solution:** Move metadata to beginning:
```bash
ffmpeg -i input.mp4 -c copy -movflags +faststart output.mp4
```

## Filter Issues

### Filter Chain Errors

**Error:** "No such filter" or "Invalid filter graph"

**Common fixes:**

1. **Escape special characters in Windows:**
```bash
# Windows CMD needs different escaping
ffmpeg -i input.mp4 -vf "drawtext=text='Hello World':fontsize=48" output.mp4
```

2. **Quote filter values properly:**
```bash
-vf "drawtext=text='Text with spaces':fontsize=48"
```

3. **Check filter availability:**
```bash
ffmpeg -filters | findstr drawtext
```

### Drawtext Font Issues (Windows)

**Error:** "Cannot find font" or garbled text.

**Solution:** Specify full font path:
```bash
-vf "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='Hello':fontsize=48"
```

Note: Use forward slashes and escape the colon on Windows.

## Diagnostic Commands

### Analyze Input File
```bash
ffprobe -v error -show_format -show_streams input.mp4
```

### Check for Errors
```bash
ffmpeg -v error -i input.mp4 -f null NUL
```

### Detailed Stream Info
```bash
ffprobe -v quiet -print_format json -show_format -show_streams input.mp4
```

### Detect Scene Changes
```bash
ffmpeg -i input.mp4 -vf "select='gt(scene,0.4)',showinfo" -f null NUL 2>&1 | grep showinfo
```

### Check Frame Rate Consistency
```bash
ffprobe -v error -select_streams v -show_entries frame=pkt_pts_time,pkt_duration_time input.mp4
```

## Recovery Strategies

### Partial File Recovery

If FFmpeg crashes mid-process:

1. **Check what was written:**
```bash
ffprobe -v error -show_format partially_encoded.mp4
```

2. **Try to repair:**
```bash
ffmpeg -i partially_encoded.mp4 -c copy repaired.mp4
```

3. **Use untrunc tool for MP4 repair:**
```bash
# Requires working reference file of same codec
untrunc reference.mp4 corrupted.mp4
```

### Checkpoint Strategy for Long Videos

Process in chunks and save progress:

```python
import subprocess
import os

def process_with_checkpoints(input_path, chunk_duration=600):
    """Process long video in chunks with checkpoint saves."""
    # Get duration
    # Split into chunks
    # Process each chunk
    # Save checkpoint file after each
    # On resume, skip completed chunks
    # Concatenate at end
```

## Common Windows-Specific Issues

### Path with Spaces
```bash
ffmpeg -i "C:\My Videos\input.mp4" output.mp4
```

### PowerShell Escaping
```powershell
ffmpeg -i input.mp4 -vf "drawtext=text='Hello':fontsize=48" output.mp4
# Use single quotes inside double quotes
```

### Long Path Names
Enable long paths in Windows or use shorter paths.

### Permission Denied
Run as administrator or check file isn't open in another program.
