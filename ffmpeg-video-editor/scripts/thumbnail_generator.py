#!/usr/bin/env python3
"""
Thumbnail Generator - Extract and enhance video thumbnails for YouTube.
Supports key frame extraction, scene detection, text overlay, and YouTube sizing.
"""

import subprocess
import sys
import json
import os
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ThumbnailResult:
    """Result of thumbnail extraction."""
    path: str
    timestamp: float
    width: int
    height: int


def get_video_duration(input_path: str) -> float:
    """Get video duration in seconds."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 0))


def extract_thumbnail(
    input_path: str,
    output_path: str,
    timestamp: float,
    width: int = 1280,
    height: int = 720
) -> ThumbnailResult:
    """
    Extract a single thumbnail at specified timestamp.
    
    Args:
        input_path: Source video path
        output_path: Output image path
        timestamp: Time in seconds to extract
        width: Output width (default 1280 for YouTube)
        height: Output height (default 720 for YouTube)
    
    Returns:
        ThumbnailResult with extraction details
    """
    # Scale filter that maintains aspect ratio and pads to exact size
    scale_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-ss', str(timestamp),
        '-i', input_path,
        '-vframes', '1',
        '-vf', scale_filter,
        output_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to extract thumbnail: {result.stderr}")
    
    return ThumbnailResult(
        path=output_path,
        timestamp=timestamp,
        width=width,
        height=height
    )


def extract_multiple_thumbnails(
    input_path: str,
    output_dir: str,
    timestamps: Optional[List[float]] = None,
    count: int = 5,
    width: int = 1280,
    height: int = 720,
    prefix: str = "thumb"
) -> List[ThumbnailResult]:
    """
    Extract multiple thumbnails from video.
    
    Args:
        input_path: Source video path
        output_dir: Directory for output images
        timestamps: Specific timestamps to extract (if None, auto-distribute)
        count: Number of thumbnails if timestamps not provided
        width: Output width
        height: Output height
        prefix: Filename prefix
    
    Returns:
        List of ThumbnailResult objects
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    duration = get_video_duration(input_path)
    
    if timestamps is None:
        # Auto-distribute timestamps (skip first and last 10%)
        start = duration * 0.1
        end = duration * 0.9
        interval = (end - start) / (count - 1) if count > 1 else 0
        timestamps = [start + i * interval for i in range(count)]
    
    results = []
    for i, ts in enumerate(timestamps):
        output_path = str(Path(output_dir) / f"{prefix}_{i+1:02d}.png")
        result = extract_thumbnail(input_path, output_path, ts, width, height)
        results.append(result)
    
    return results


def detect_scene_changes(
    input_path: str,
    threshold: float = 0.4,
    max_scenes: int = 10
) -> List[float]:
    """
    Detect scene changes in video for thumbnail candidates.
    
    Args:
        input_path: Source video path
        threshold: Scene change detection threshold (0-1)
        max_scenes: Maximum number of scenes to return
    
    Returns:
        List of timestamps where scene changes occur
    """
    cmd = [
        'ffmpeg', '-v', 'warning',
        '-i', input_path,
        '-vf', f"select='gt(scene,{threshold})',showinfo",
        '-f', 'null', '-'
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Parse timestamps from showinfo output
    timestamps = []
    for line in result.stderr.split('\n'):
        if 'pts_time:' in line:
            try:
                pts_part = line.split('pts_time:')[1].split()[0]
                timestamps.append(float(pts_part))
            except (IndexError, ValueError):
                continue
    
    # Limit to max_scenes, evenly distributed
    if len(timestamps) > max_scenes:
        step = len(timestamps) / max_scenes
        timestamps = [timestamps[int(i * step)] for i in range(max_scenes)]
    
    return timestamps


def add_text_overlay(
    input_image: str,
    output_image: str,
    text: str,
    position: str = "bottom",
    font_size: int = 48,
    font_color: str = "white",
    bg_color: str = "black@0.7",
    font_file: Optional[str] = None
) -> str:
    """
    Add text overlay to thumbnail.
    
    Args:
        input_image: Source image path
        output_image: Output image path
        text: Text to overlay
        position: "top", "center", or "bottom"
        font_size: Font size in pixels
        font_color: Font color
        bg_color: Background box color
        font_file: Path to font file (optional)
    
    Returns:
        Output image path
    """
    # Position calculations
    positions = {
        "top": ("(w-tw)/2", "50"),
        "center": ("(w-tw)/2", "(h-th)/2"),
        "bottom": ("(w-tw)/2", "h-th-50")
    }
    x, y = positions.get(position, positions["bottom"])
    
    # Build drawtext filter
    filter_parts = [
        f"text='{text}'",
        f"fontsize={font_size}",
        f"fontcolor={font_color}",
        f"x={x}",
        f"y={y}",
        "box=1",
        f"boxcolor={bg_color}",
        "boxborderw=15"
    ]
    
    if font_file:
        # Escape path for Windows
        escaped_font = font_file.replace('\\', '/').replace(':', '\\:')
        filter_parts.append(f"fontfile='{escaped_font}'")
    
    drawtext_filter = f"drawtext={':'.join(filter_parts)}"
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_image,
        '-vf', drawtext_filter,
        output_image
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add text overlay: {result.stderr}")
    
    return output_image


def create_thumbnail_with_border(
    input_image: str,
    output_image: str,
    border_width: int = 5,
    border_color: str = "white"
) -> str:
    """Add border to thumbnail."""
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_image,
        '-vf', f"pad=w=iw+{border_width*2}:h=ih+{border_width*2}:"
               f"x={border_width}:y={border_width}:color={border_color}",
        output_image
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add border: {result.stderr}")
    
    return output_image


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS."""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate YouTube thumbnails")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("-o", "--output-dir", default=".",
                        help="Output directory for thumbnails")
    parser.add_argument("-n", "--count", type=int, default=5,
                        help="Number of thumbnails to generate (default: 5)")
    parser.add_argument("-t", "--timestamps", help="Comma-separated timestamps (e.g., '10,30,60')")
    parser.add_argument("--scene-detect", action="store_true",
                        help="Use scene detection for thumbnail selection")
    parser.add_argument("--text", help="Text to overlay on thumbnails")
    parser.add_argument("--text-position", choices=["top", "center", "bottom"],
                        default="bottom", help="Position for text overlay")
    parser.add_argument("-W", "--width", type=int, default=1280,
                        help="Thumbnail width (default: 1280)")
    parser.add_argument("-H", "--height", type=int, default=720,
                        help="Thumbnail height (default: 720)")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    try:
        # Parse timestamps if provided
        timestamps = None
        if args.timestamps:
            timestamps = [float(t.strip()) for t in args.timestamps.split(',')]
        elif args.scene_detect:
            if not args.quiet:
                print("Detecting scene changes...")
            timestamps = detect_scene_changes(args.input, max_scenes=args.count)
            if not args.quiet:
                print(f"Found {len(timestamps)} scene changes")
        
        # Extract thumbnails
        if not args.quiet:
            print(f"Extracting {args.count if timestamps is None else len(timestamps)} thumbnails...")
        
        base_name = Path(args.input).stem
        results = extract_multiple_thumbnails(
            args.input,
            args.output_dir,
            timestamps=timestamps,
            count=args.count,
            width=args.width,
            height=args.height,
            prefix=f"{base_name}_thumb"
        )
        
        # Add text overlay if requested
        if args.text:
            if not args.quiet:
                print(f"Adding text overlay: '{args.text}'")
            
            for result in results:
                add_text_overlay(
                    result.path,
                    result.path,
                    args.text,
                    position=args.text_position
                )
        
        # Print summary
        if not args.quiet:
            print("\n" + "=" * 50)
            print("THUMBNAILS GENERATED")
            print("=" * 50)
            for result in results:
                print(f"  [{format_timestamp(result.timestamp)}] {Path(result.path).name}")
            print(f"\nSaved to: {args.output_dir}")
            print(f"Size: {args.width}x{args.height} (YouTube optimized)")
        
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
