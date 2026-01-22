#!/usr/bin/env python3
"""
Preview Generator - Generate low-res preview clips for review before final render.
Supports quick previews of edits, effects, and filters.
"""

import subprocess
import sys
import os
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any
import json


def get_video_duration(input_path: str) -> float:
    """Get video duration in seconds."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 0))


def generate_preview(
    input_path: str,
    output_path: Optional[str] = None,
    start_time: float = 0,
    duration: float = 10,
    width: int = 640,
    video_filters: Optional[str] = None,
    audio_filters: Optional[str] = None,
    show_progress: bool = True
) -> str:
    """
    Generate a low-resolution preview clip.
    
    Args:
        input_path: Source video path
        output_path: Output path (auto-generated if None)
        start_time: Start time in seconds
        duration: Preview duration in seconds
        width: Preview width (height auto-calculated)
        video_filters: Additional video filters to preview
        audio_filters: Additional audio filters to preview
        show_progress: Show progress
    
    Returns:
        Output path
    """
    if output_path is None:
        input_p = Path(input_path)
        output_path = str(input_p.parent / f"{input_p.stem}_preview.mp4")
    
    # Build video filter chain
    vf_parts = [f"scale={width}:-2"]
    if video_filters:
        vf_parts.append(video_filters)
    vf = ",".join(vf_parts)
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-ss', str(start_time),
        '-i', input_path,
        '-t', str(duration),
        '-vf', vf,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
    ]
    
    if audio_filters:
        cmd.extend(['-af', audio_filters])
    
    cmd.extend([
        '-c:a', 'aac', '-b:a', '128k',
        output_path
    ])
    
    if show_progress:
        print(f"Generating preview: {start_time}s to {start_time + duration}s")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to generate preview: {result.stderr}")
    
    if show_progress:
        print(f"Preview saved: {output_path}")
    
    return output_path


def generate_effect_comparison(
    input_path: str,
    output_path: Optional[str] = None,
    effect_filter: str = "",
    start_time: float = 0,
    duration: float = 5,
    show_progress: bool = True
) -> str:
    """
    Generate a side-by-side comparison preview (original vs effect).
    
    Args:
        input_path: Source video path
        output_path: Output path
        effect_filter: Video filter to compare
        start_time: Start time
        duration: Preview duration
        show_progress: Show progress
    
    Returns:
        Output path
    """
    if output_path is None:
        input_p = Path(input_path)
        output_path = str(input_p.parent / f"{input_p.stem}_comparison.mp4")
    
    # Create filter complex for side-by-side comparison
    # Left side: original, Right side: with effect
    filter_complex = (
        f"[0:v]split[original][foreffect];"
        f"[foreffect]{effect_filter}[effected];"
        f"[original]scale=480:-2[left];"
        f"[effected]scale=480:-2[right];"
        f"[left][right]hstack=inputs=2[out]"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-ss', str(start_time),
        '-i', input_path,
        '-t', str(duration),
        '-filter_complex', filter_complex,
        '-map', '[out]',
        '-map', '0:a?',
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
        '-c:a', 'aac', '-b:a', '128k',
        output_path
    ]
    
    if show_progress:
        print(f"Generating comparison preview with filter: {effect_filter}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to generate comparison: {result.stderr}")
    
    return output_path


def generate_trim_preview(
    input_path: str,
    segments: List[Dict[str, float]],
    output_path: Optional[str] = None,
    show_progress: bool = True
) -> str:
    """
    Generate preview of trimmed/cut video.
    
    Args:
        input_path: Source video path
        segments: List of dicts with 'start' and 'end' keys
        output_path: Output path
        show_progress: Show progress
    
    Returns:
        Output path
    """
    if output_path is None:
        input_p = Path(input_path)
        output_path = str(input_p.parent / f"{input_p.stem}_trim_preview.mp4")
    
    # Create temp directory for segment clips
    with tempfile.TemporaryDirectory() as temp_dir:
        segment_files = []
        
        for i, seg in enumerate(segments):
            if show_progress:
                print(f"Processing segment {i+1}/{len(segments)}: "
                      f"{seg['start']:.1f}s - {seg['end']:.1f}s")
            
            seg_file = os.path.join(temp_dir, f"seg_{i:04d}.mp4")
            segment_files.append(seg_file)
            
            duration = seg['end'] - seg['start']
            
            cmd = [
                'ffmpeg', '-v', 'warning', '-y',
                '-ss', str(seg['start']),
                '-i', input_path,
                '-t', str(duration),
                '-vf', 'scale=640:-2',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
                '-c:a', 'aac', '-b:a', '128k',
                '-avoid_negative_ts', 'make_zero',
                seg_file
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"Failed to extract segment: {result.stderr}")
        
        # Create concat file
        concat_file = os.path.join(temp_dir, "concat.txt")
        with open(concat_file, 'w') as f:
            for seg_file in segment_files:
                f.write(f"file '{seg_file}'\n")
        
        # Concatenate
        if show_progress:
            print("Concatenating segments...")
        
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to concatenate: {result.stderr}")
    
    return output_path


def generate_speed_preview(
    input_path: str,
    speed: float,
    output_path: Optional[str] = None,
    start_time: float = 0,
    duration: float = 10,
    show_progress: bool = True
) -> str:
    """
    Generate preview with speed change.
    
    Args:
        input_path: Source video path
        speed: Speed multiplier (2.0 = 2x faster, 0.5 = half speed)
        output_path: Output path
        start_time: Start time
        duration: Duration to preview (in output time)
        show_progress: Show progress
    
    Returns:
        Output path
    """
    if output_path is None:
        input_p = Path(input_path)
        output_path = str(input_p.parent / f"{input_p.stem}_speed_preview.mp4")
    
    # Calculate source duration needed
    source_duration = duration * speed
    
    # PTS filter for video speed (inverse of speed multiplier)
    pts_factor = 1 / speed
    
    # atempo has limits (0.5 to 2.0), chain if needed
    atempo_filters = []
    remaining_speed = speed
    while remaining_speed > 2.0:
        atempo_filters.append("atempo=2.0")
        remaining_speed /= 2.0
    while remaining_speed < 0.5:
        atempo_filters.append("atempo=0.5")
        remaining_speed /= 0.5
    atempo_filters.append(f"atempo={remaining_speed}")
    
    af = ",".join(atempo_filters)
    vf = f"scale=640:-2,setpts={pts_factor}*PTS"
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-ss', str(start_time),
        '-i', input_path,
        '-t', str(source_duration),
        '-vf', vf,
        '-af', af,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28',
        '-c:a', 'aac', '-b:a', '128k',
        output_path
    ]
    
    if show_progress:
        print(f"Generating {speed}x speed preview...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to generate speed preview: {result.stderr}")
    
    return output_path


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate video previews")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument("-s", "--start", type=float, default=0,
                        help="Start time in seconds (default: 0)")
    parser.add_argument("-d", "--duration", type=float, default=10,
                        help="Duration in seconds (default: 10)")
    parser.add_argument("-w", "--width", type=int, default=640,
                        help="Preview width (default: 640)")
    parser.add_argument("-vf", "--video-filter",
                        help="Video filter to preview")
    parser.add_argument("-af", "--audio-filter",
                        help="Audio filter to preview")
    parser.add_argument("--compare", action="store_true",
                        help="Generate side-by-side comparison")
    parser.add_argument("--speed", type=float,
                        help="Speed multiplier for preview")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    try:
        if args.speed:
            result = generate_speed_preview(
                args.input,
                args.speed,
                args.output,
                args.start,
                args.duration,
                not args.quiet
            )
        elif args.compare and args.video_filter:
            result = generate_effect_comparison(
                args.input,
                args.output,
                args.video_filter,
                args.start,
                args.duration,
                not args.quiet
            )
        else:
            result = generate_preview(
                args.input,
                args.output,
                args.start,
                args.duration,
                args.width,
                args.video_filter,
                args.audio_filter,
                not args.quiet
            )
        
        if not args.quiet:
            # Get preview info
            info_cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', result
            ]
            info_result = subprocess.run(info_cmd, capture_output=True, text=True)
            info = json.loads(info_result.stdout)
            fmt = info.get("format", {})
            
            print("\n" + "=" * 50)
            print("PREVIEW GENERATED")
            print("=" * 50)
            print(f"Output: {result}")
            print(f"Duration: {float(fmt.get('duration', 0)):.1f}s")
            print(f"Size: {int(fmt.get('size', 0)) / 1024:.1f} KB")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
