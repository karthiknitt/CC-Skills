# FFmpeg Commands Reference

Quick reference for common FFmpeg flags and filters.

## Basic Structure

```bash
ffmpeg -i input.mp4 [options] output.mp4
```

## Input/Output Options

| Flag | Purpose | Example |
|------|---------|---------|
| `-i` | Input file | `-i video.mp4` |
| `-y` | Overwrite output | `-y output.mp4` |
| `-n` | Never overwrite | `-n output.mp4` |
| `-ss` | Seek to position | `-ss 00:01:30` or `-ss 90` |
| `-t` | Duration | `-t 60` (60 seconds) |
| `-to` | End position | `-to 00:05:00` |

## Video Codecs

| Codec | Flag | Notes |
|-------|------|-------|
| H.264 | `-c:v libx264` | Best compatibility |
| H.265/HEVC | `-c:v libx265` | Better compression, slower |
| VP9 | `-c:v libvpx-vp9` | WebM format |
| Copy | `-c:v copy` | No re-encoding (fast) |

## Video Quality

**CRF (Constant Rate Factor):** Lower = better quality, larger file
```bash
-crf 18  # High quality
-crf 23  # Default/balanced
-crf 28  # Lower quality, smaller file
```

**Presets:** Speed vs compression tradeoff
```bash
-preset ultrafast  # Fastest, largest file
-preset fast
-preset medium     # Default
-preset slow       # Best compression
-preset veryslow   # Smallest file, very slow
```

## Audio Codecs

| Codec | Flag | Notes |
|-------|------|-------|
| AAC | `-c:a aac` | Best compatibility |
| MP3 | `-c:a libmp3lame` | Legacy support |
| Opus | `-c:a libopus` | Best quality/size |
| Copy | `-c:a copy` | No re-encoding |

**Audio bitrate:**
```bash
-b:a 128k   # Standard
-b:a 192k   # Good quality
-b:a 256k   # High quality
-b:a 320k   # Maximum MP3
```

## Video Filters (-vf)

### Scaling
```bash
-vf "scale=1920:1080"        # Exact size
-vf "scale=1280:-1"          # Width 1280, auto height
-vf "scale=-2:720"           # Height 720, auto width (divisible by 2)
-vf "scale=iw/2:ih/2"        # Half size
```

### Cropping
```bash
-vf "crop=w:h:x:y"           # Crop to w×h starting at x,y
-vf "crop=1280:720:100:50"   # 1280×720 from position 100,50
-vf "crop=in_w-200:in_h"     # Remove 200px from width
```

### Speed Changes
```bash
-vf "setpts=0.5*PTS"         # 2× speed (halve timestamps)
-vf "setpts=2*PTS"           # 0.5× speed (double timestamps)
-filter:a "atempo=2.0"       # Audio 2× speed (use with video)
```

### Rotation & Flipping
```bash
-vf "transpose=1"            # 90° clockwise
-vf "transpose=2"            # 90° counter-clockwise
-vf "hflip"                  # Horizontal flip
-vf "vflip"                  # Vertical flip
```

### Color & Effects
```bash
-vf "eq=brightness=0.1:contrast=1.2:saturation=1.3"
-vf "colorbalance=rs=0.3"    # Red shadows
-vf "unsharp=5:5:1.0"        # Sharpen
-vf "gblur=sigma=5"          # Gaussian blur
-vf "reverse"                # Reverse video
```

### Text Overlay (drawtext)
```bash
-vf "drawtext=text='Hello':fontsize=48:fontcolor=white:x=100:y=100"
-vf "drawtext=textfile=text.txt:fontsize=36:fontcolor=white:x=(w-tw)/2:y=h-100"
```

**Positioning:**
- `x=(w-tw)/2` - Center horizontally
- `y=(h-th)/2` - Center vertically
- `y=h-100` - 100px from bottom

**With background box:**
```bash
-vf "drawtext=text='Title':fontsize=48:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=10:x=(w-tw)/2:y=50"
```

### Fade Effects
```bash
-vf "fade=t=in:st=0:d=1"     # Fade in, start 0s, duration 1s
-vf "fade=t=out:st=9:d=1"    # Fade out at 9s for 1s
```

### Picture-in-Picture
```bash
-filter_complex "[0:v][1:v]overlay=W-w-10:H-h-10[out]" -map "[out]"
# Main video [0], overlay [1] at bottom-right with 10px margin
```

### Chroma Key (Green Screen)
```bash
-filter_complex "[1:v]chromakey=0x00FF00:0.1:0.2[fg];[0:v][fg]overlay[out]"
# Remove green (0x00FF00), similarity 0.1, blend 0.2
```

## Audio Filters (-af)

### Volume
```bash
-af "volume=2"               # Double volume
-af "volume=0.5"             # Half volume
-af "volume=6dB"             # Increase by 6dB
```

### Normalization
```bash
-af "loudnorm"               # EBU R128 loudness normalization
-af "dynaudnorm"             # Dynamic audio normalization
```

### Noise Reduction
```bash
-af "afftdn=nf=-25"          # FFT denoise, noise floor -25dB
-af "highpass=f=200"         # Remove frequencies below 200Hz
-af "lowpass=f=3000"         # Remove frequencies above 3000Hz
```

### Silence Detection
```bash
-af "silencedetect=noise=-30dB:d=0.5"  # Detect silence below -30dB, min 0.5s
```

### Silence Removal
```bash
-af "silenceremove=start_periods=1:start_silence=0.5:start_threshold=-30dB"
```

## Combining Filters

Use comma for sequential filters:
```bash
-vf "scale=1920:1080,eq=contrast=1.1,unsharp=5:5:0.5"
```

Use filter_complex for multiple inputs:
```bash
-filter_complex "[0:v]scale=1920:1080[scaled];[scaled]drawtext=text='Title':fontsize=48[out]"
```

## Concatenation

**File list method (same codecs):**
```bash
# filelist.txt:
# file 'intro.mp4'
# file 'main.mp4'
# file 'outro.mp4'
ffmpeg -f concat -safe 0 -i filelist.txt -c copy output.mp4
```

**Filter method (different codecs):**
```bash
ffmpeg -i intro.mp4 -i main.mp4 -i outro.mp4 \
  -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" \
  -map "[v]" -map "[a]" output.mp4
```

## Extraction

**Extract audio:**
```bash
ffmpeg -i video.mp4 -vn -c:a copy audio.aac
ffmpeg -i video.mp4 -vn -c:a libmp3lame -b:a 192k audio.mp3
```

**Extract frames:**
```bash
ffmpeg -i video.mp4 -vf "fps=1" frame_%04d.png      # 1 frame/sec
ffmpeg -i video.mp4 -ss 00:01:30 -vframes 1 thumb.png  # Single frame
```

**Extract segment:**
```bash
ffmpeg -i video.mp4 -ss 00:01:00 -to 00:02:00 -c copy segment.mp4
```

## Format Conversion

```bash
ffmpeg -i input.mov -c:v libx264 -c:a aac output.mp4
ffmpeg -i input.mp4 -c:v libvpx-vp9 -c:a libopus output.webm
ffmpeg -i input.mp4 -vf "fps=10,scale=480:-1" output.gif
```

## Progress & Debugging

```bash
-progress pipe:1             # Output progress to stdout
-stats                       # Show encoding stats
-v quiet                     # Suppress output
-v error                     # Show only errors
-v info                      # Default verbosity
```

## Hardware Acceleration (Windows)

**NVIDIA NVENC:**
```bash
-c:v h264_nvenc -preset p4 -cq 23
```

**Intel QuickSync:**
```bash
-c:v h264_qsv -preset medium -global_quality 23
```

**AMD AMF:**
```bash
-c:v h264_amf -quality quality -rc cqp -qp_i 23 -qp_p 23
```
