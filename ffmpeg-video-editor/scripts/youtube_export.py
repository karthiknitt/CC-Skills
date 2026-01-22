#!/usr/bin/env python3
"""
YouTube Export - Optimized video encoding for YouTube uploads.
Includes presets for 1080p, 4K, and Shorts with metadata generation.
"""

import subprocess
import sys
import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List


# YouTube-optimized encoding presets
PRESETS = {
    "1080p": {
        "description": "Full HD 1920x1080 for standard YouTube videos",
        "vcodec": "libx264",
        "preset": "slow",
        "crf": "18",
        "profile": "high",
        "level": "4.2",
        "vf": "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black",
        "acodec": "aac",
        "ab": "192k",
        "ar": "48000"
    },
    "1080p_60": {
        "description": "Full HD 1920x1080 at 60fps",
        "vcodec": "libx264",
        "preset": "slow",
        "crf": "18",
        "profile": "high",
        "level": "4.2",
        "vf": "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,fps=60",
        "acodec": "aac",
        "ab": "192k",
        "ar": "48000"
    },
    "4k": {
        "description": "4K UHD 3840x2160",
        "vcodec": "libx264",
        "preset": "slow",
        "crf": "18",
        "profile": "high",
        "level": "5.2",
        "vf": "scale=3840:2160:force_original_aspect_ratio=decrease,pad=3840:2160:(ow-iw)/2:(oh-ih)/2:black",
        "acodec": "aac",
        "ab": "256k",
        "ar": "48000"
    },
    "shorts": {
        "description": "YouTube Shorts 1080x1920 vertical",
        "vcodec": "libx264",
        "preset": "slow",
        "crf": "18",
        "profile": "high",
        "level": "4.2",
        "vf": "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black",
        "acodec": "aac",
        "ab": "192k",
        "ar": "48000",
        "max_duration": 60
    },
    "fast": {
        "description": "Fast encoding for previews/drafts",
        "vcodec": "libx264",
        "preset": "ultrafast",
        "crf": "23",
        "vf": "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:black",
        "acodec": "aac",
        "ab": "128k",
        "ar": "48000"
    }
}


def get_video_info(input_path: str) -> Dict[str, Any]:
    """Get video information using ffprobe."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(result.stdout)


def export_for_youtube(
    input_path: str,
    output_path: str,
    preset: str = "1080p",
    normalize_audio: bool = True,
    show_progress: bool = True,
    extra_filters: Optional[str] = None
) -> Dict[str, Any]:
    """
    Export video with YouTube-optimized settings.
    
    Args:
        input_path: Source video path
        output_path: Output video path
        preset: Encoding preset name
        normalize_audio: Apply loudness normalization
        show_progress: Show encoding progress
        extra_filters: Additional video filters to apply
    
    Returns:
        Dict with export summary
    """
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset}. Available: {list(PRESETS.keys())}")
    
    settings = PRESETS[preset]
    
    # Build video filter chain
    vf = settings.get("vf", "")
    if extra_filters:
        vf = f"{extra_filters},{vf}" if vf else extra_filters
    
    # Build audio filter chain
    af = ""
    if normalize_audio:
        af = "loudnorm=I=-14:TP=-1.5:LRA=11"
    
    # Build FFmpeg command
    cmd = ['ffmpeg', '-v', 'warning', '-y', '-i', input_path]
    
    # Video settings
    cmd.extend(['-c:v', settings['vcodec']])
    if 'preset' in settings:
        cmd.extend(['-preset', settings['preset']])
    if 'crf' in settings:
        cmd.extend(['-crf', settings['crf']])
    if 'profile' in settings:
        cmd.extend(['-profile:v', settings['profile']])
    if 'level' in settings:
        cmd.extend(['-level', settings['level']])
    if vf:
        cmd.extend(['-vf', vf])
    
    # Audio settings
    cmd.extend(['-c:a', settings['acodec']])
    cmd.extend(['-b:a', settings['ab']])
    cmd.extend(['-ar', settings['ar']])
    if af:
        cmd.extend(['-af', af])
    
    # Duration limit for Shorts
    if 'max_duration' in settings:
        cmd.extend(['-t', str(settings['max_duration'])])
    
    # Optimize for streaming
    cmd.extend(['-movflags', '+faststart'])
    
    # Pixel format for compatibility
    cmd.extend(['-pix_fmt', 'yuv420p'])
    
    # Output
    cmd.append(output_path)
    
    if show_progress:
        print(f"Encoding with preset: {preset}")
        print(f"Settings: {settings['description']}")
        # Remove -v warning for progress
        cmd[cmd.index('-v')] = '-v'
        cmd[cmd.index('warning')] = 'info'
        cmd.extend(['-stats'])
    
    result = subprocess.run(cmd, capture_output=not show_progress, text=True)
    
    if result.returncode != 0:
        error = result.stderr if not show_progress else "Check console output"
        raise RuntimeError(f"Encoding failed: {error}")
    
    # Get output info
    output_info = get_video_info(output_path)
    output_format = output_info.get("format", {})
    
    return {
        "input_file": input_path,
        "output_file": output_path,
        "preset": preset,
        "output_duration": float(output_format.get("duration", 0)),
        "output_size_mb": round(int(output_format.get("size", 0)) / (1024 * 1024), 2),
        "output_bitrate_mbps": round(int(output_format.get("bit_rate", 0)) / 1_000_000, 2)
    }


def generate_output_filename(input_path: str, output_dir: str, suffix: str = "final") -> str:
    """Generate output filename with date prefix."""
    date_str = datetime.now().strftime("%Y%m%d")
    base_name = Path(input_path).stem
    return str(Path(output_dir) / f"{date_str}_{base_name}_{suffix}.mp4")


def generate_metadata_file(
    output_video: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None,
    chapters: Optional[List[Dict]] = None
) -> str:
    """
    Generate metadata text file for YouTube upload.
    
    Args:
        output_video: Path to the exported video
        title: Suggested video title
        description: Video description
        tags: List of suggested tags
        chapters: List of chapter dicts with start_formatted and title
    
    Returns:
        Path to metadata file
    """
    video_name = Path(output_video).stem
    metadata_path = output_video.replace('.mp4', '_metadata.txt')
    
    lines = []
    lines.append("=" * 60)
    lines.append("YOUTUBE UPLOAD METADATA")
    lines.append("=" * 60)
    lines.append("")
    
    # Title
    lines.append("SUGGESTED TITLE:")
    lines.append(title or f"[Add title for: {video_name}]")
    lines.append("")
    
    # Description with chapters
    lines.append("DESCRIPTION:")
    if description:
        lines.append(description)
        lines.append("")
    
    if chapters:
        lines.append("CHAPTERS:")
        for ch in chapters:
            lines.append(f"{ch.get('start_formatted', '0:00')} {ch.get('title', 'Chapter')}")
        lines.append("")
    
    lines.append("[Add your description here]")
    lines.append("")
    
    # Tags
    lines.append("SUGGESTED TAGS:")
    if tags:
        lines.append(", ".join(tags))
    else:
        lines.append("[Add relevant tags]")
    lines.append("")
    
    # Technical info
    lines.append("=" * 60)
    lines.append("TECHNICAL INFO")
    lines.append("=" * 60)
    
    info = get_video_info(output_video)
    fmt = info.get("format", {})
    
    lines.append(f"File: {Path(output_video).name}")
    lines.append(f"Duration: {float(fmt.get('duration', 0)):.1f} seconds")
    lines.append(f"Size: {int(fmt.get('size', 0)) / (1024*1024):.1f} MB")
    
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            lines.append(f"Video: {stream.get('width')}x{stream.get('height')} "
                        f"{stream.get('codec_name')} @ {stream.get('r_frame_rate')} fps")
        elif stream.get("codec_type") == "audio":
            lines.append(f"Audio: {stream.get('codec_name')} {stream.get('sample_rate')}Hz "
                        f"{stream.get('channels')}ch")
    
    with open(metadata_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    return metadata_path


def list_presets() -> None:
    """Print available presets."""
    print("Available YouTube Export Presets:")
    print("-" * 60)
    for name, settings in PRESETS.items():
        print(f"  {name:12} - {settings['description']}")


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Export video for YouTube")
    parser.add_argument("input", nargs="?", help="Input video file")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("-d", "--output-dir", default=r"D:\Edited_Videos",
                        help="Output directory (default: D:\\Edited_Videos)")
    parser.add_argument("-p", "--preset", default="1080p",
                        help="Encoding preset (default: 1080p)")
    parser.add_argument("--no-normalize", action="store_true",
                        help="Skip audio normalization")
    parser.add_argument("--metadata", action="store_true",
                        help="Generate metadata file")
    parser.add_argument("--title", help="Video title for metadata")
    parser.add_argument("--tags", help="Comma-separated tags for metadata")
    parser.add_argument("--list-presets", action="store_true",
                        help="List available presets")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    if args.list_presets:
        list_presets()
        return
    
    if not args.input:
        parser.print_help()
        return
    
    try:
        # Ensure output directory exists
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine output path
        if args.output:
            output_path = args.output
        else:
            output_path = generate_output_filename(args.input, str(output_dir))
        
        # Export video
        result = export_for_youtube(
            args.input,
            output_path,
            preset=args.preset,
            normalize_audio=not args.no_normalize,
            show_progress=not args.quiet
        )
        
        # Generate metadata if requested
        metadata_path = None
        if args.metadata:
            tags = args.tags.split(',') if args.tags else None
            metadata_path = generate_metadata_file(
                output_path,
                title=args.title,
                tags=tags
            )
        
        # Print summary
        if not args.quiet:
            print("\n" + "=" * 60)
            print("YOUTUBE EXPORT COMPLETE")
            print("=" * 60)
            print(f"Output: {result['output_file']}")
            print(f"Preset: {result['preset']}")
            print(f"Duration: {result['output_duration']:.1f}s")
            print(f"Size: {result['output_size_mb']:.1f} MB")
            print(f"Bitrate: {result['output_bitrate_mbps']:.2f} Mbps")
            if metadata_path:
                print(f"Metadata: {metadata_path}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
