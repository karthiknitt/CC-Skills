# YouTube Encoding Specifications

Recommended settings for YouTube uploads (as of 2024).

## Container & Codec

| Setting | Recommendation |
|---------|----------------|
| Container | MP4 |
| Video Codec | H.264 (AVC) |
| Audio Codec | AAC-LC |
| Frame Rate | Match source (24, 25, 30, 48, 50, 60 fps) |
| Color Space | BT.709 |
| Chroma Subsampling | 4:2:0 |

## Resolution & Bitrate

### Standard Dynamic Range (SDR)

| Resolution | Aspect | Video Bitrate | Audio Bitrate |
|------------|--------|---------------|---------------|
| 2160p (4K) | 16:9 | 35-45 Mbps | 384 kbps |
| 1440p (2K) | 16:9 | 16-24 Mbps | 384 kbps |
| 1080p | 16:9 | 8-12 Mbps | 384 kbps |
| 720p | 16:9 | 5-7.5 Mbps | 384 kbps |
| 480p | 16:9 | 2.5-4 Mbps | 128 kbps |
| 360p | 16:9 | 1-1.5 Mbps | 128 kbps |

### High Frame Rate (48-60 fps)

Multiply standard bitrates by 1.5×:

| Resolution | Bitrate (60fps) |
|------------|-----------------|
| 2160p | 53-68 Mbps |
| 1440p | 24-36 Mbps |
| 1080p | 12-18 Mbps |
| 720p | 7.5-11 Mbps |

## YouTube Shorts

| Setting | Value |
|---------|-------|
| Aspect Ratio | 9:16 (vertical) |
| Resolution | 1080×1920 |
| Max Duration | 60 seconds |
| Video Bitrate | 8-12 Mbps |
| Audio Bitrate | 192 kbps |

## FFmpeg Presets

### 1080p Standard (Recommended)
```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset slow -crf 18 \
  -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
  -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart \
  -y output.mp4
```

### 4K Standard
```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset slow -crf 18 \
  -vf "scale=3840:2160:force_original_aspect_ratio=decrease,pad=3840:2160:(ow-iw)/2:(oh-ih)/2" \
  -c:a aac -b:a 256k -ar 48000 \
  -movflags +faststart \
  -y output.mp4
```

### YouTube Shorts
```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset slow -crf 18 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2" \
  -c:a aac -b:a 192k -ar 48000 \
  -t 60 \
  -movflags +faststart \
  -y output_short.mp4
```

### High Quality (Archival)
```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset veryslow -crf 15 \
  -profile:v high -level 4.2 \
  -c:a aac -b:a 320k -ar 48000 \
  -movflags +faststart \
  -y output_hq.mp4
```

### Fast Encoding (Preview/Draft)
```bash
ffmpeg -i input.mp4 \
  -c:v libx264 -preset ultrafast -crf 23 \
  -c:a aac -b:a 128k \
  -y output_draft.mp4
```

## Important Flags

| Flag | Purpose |
|------|---------|
| `-movflags +faststart` | Move metadata to start for streaming |
| `-profile:v high` | H.264 High Profile for quality |
| `-level 4.2` | Compatibility level |
| `-ar 48000` | Audio sample rate (48kHz) |
| `-pix_fmt yuv420p` | Pixel format for compatibility |

## Thumbnail Specifications

| Setting | Value |
|---------|-------|
| Resolution | 1280×720 (minimum) |
| Aspect Ratio | 16:9 |
| Format | JPG, PNG, GIF, BMP |
| Max File Size | 2 MB |
| Recommended | 1280×720 PNG |

**Extract thumbnail:**
```bash
ffmpeg -i input.mp4 -ss 00:00:30 -vframes 1 \
  -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2" \
  thumbnail.png
```

## Chapter Metadata

**Embed chapters in MP4:**
```bash
ffmpeg -i input.mp4 -i chapters.txt -map_metadata 1 -c copy output.mp4
```

**chapters.txt format (FFMETADATA):**
```
;FFMETADATA1

[CHAPTER]
TIMEBASE=1/1000
START=0
END=60000
title=Introduction

[CHAPTER]
TIMEBASE=1/1000
START=60000
END=180000
title=Setup Guide

[CHAPTER]
TIMEBASE=1/1000
START=180000
END=300000
title=Main Tutorial
```

**YouTube description format:**
```
0:00 Introduction
1:00 Setup Guide
3:00 Main Tutorial
5:30 Advanced Tips
8:00 Conclusion
```

Note: First chapter must start at 0:00, minimum 3 chapters, each at least 10 seconds.

## Audio Normalization for YouTube

YouTube applies loudness normalization to -14 LUFS. Pre-normalize for consistency:

```bash
ffmpeg -i input.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11" \
  -c:v copy -c:a aac -b:a 192k output.mp4
```

## Aspect Ratio Handling

**Letterbox (add black bars):**
```bash
-vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black"
```

**Crop to fill:**
```bash
-vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"
```

**Blur background (vertical video in horizontal):**
```bash
-filter_complex "[0:v]scale=1920:1080,boxblur=20:20[bg];[0:v]scale=-1:1080[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2"
```
