#!/usr/bin/env python3
"""
Video Concatenation - Join intro, main content, and outro clips.
Supports transitions and handles different source formats.
"""

import subprocess
import sys
import os
import tempfile
from pathlib import Path
from typing import List, Optional
import json


def get_video_info(input_path: str) -> dict:
    """Get video stream info."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_streams', '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(result.stdout)


def normalize_video(
    input_path: str,
    output_path: str,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    sample_rate: int = 48000
) -> str:
    """
    Normalize video to consistent format for concatenation.
    """
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"fps={fps},format=yuv420p"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vf', vf,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
        '-c:a', 'aac', '-b:a', '192k', '-ar', str(sample_rate), '-ac', '2',
        output_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to normalize video: {result.stderr}")
    
    return output_path


def concat_videos_simple(
    input_files: List[str],
    output_path: str,
    show_progress: bool = True
) -> str:
    """
    Simple concatenation for videos with same codec/format.
    Uses stream copy (fast, no re-encoding).
    """
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for input_file in input_files:
            # Escape path for FFmpeg
            escaped = input_file.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")
        concat_file = f.name
    
    try:
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]
        
        if show_progress:
            print(f"Concatenating {len(input_files)} files...")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Concatenation failed: {result.stderr}")
    finally:
        os.unlink(concat_file)
    
    return output_path


def concat_videos_filter(
    input_files: List[str],
    output_path: str,
    normalize: bool = True,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    show_progress: bool = True
) -> str:
    """
    Concatenation using filter method (handles different formats).
    Re-encodes all inputs to consistent format.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        normalized_files = []
        
        if normalize:
            # Normalize all inputs first
            for i, input_file in enumerate(input_files):
                if show_progress:
                    print(f"Normalizing {i+1}/{len(input_files)}: {Path(input_file).name}")
                
                norm_file = os.path.join(temp_dir, f"norm_{i:04d}.mp4")
                normalize_video(input_file, norm_file, width, height, fps)
                normalized_files.append(norm_file)
        else:
            normalized_files = input_files
        
        # Use concat demuxer for normalized files
        concat_file = os.path.join(temp_dir, "concat.txt")
        with open(concat_file, 'w') as f:
            for nf in normalized_files:
                escaped = nf.replace("'", "'\\''")
                f.write(f"file '{escaped}'\n")
        
        if show_progress:
            print("Concatenating...")
        
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Concatenation failed: {result.stderr}")
    
    return output_path


def add_intro_outro(
    main_video: str,
    output_path: str,
    intro: Optional[str] = None,
    outro: Optional[str] = None,
    normalize: bool = True,
    show_progress: bool = True
) -> str:
    """
    Add intro and/or outro to main video.
    
    Args:
        main_video: Main video path
        output_path: Output path
        intro: Intro video path (optional)
        outro: Outro video path (optional)
        normalize: Normalize all videos to same format
        show_progress: Show progress
    
    Returns:
        Output path
    """
    # Build list of videos to concatenate
    videos = []
    if intro:
        videos.append(intro)
    videos.append(main_video)
    if outro:
        videos.append(outro)
    
    if len(videos) == 1:
        # No intro/outro, just copy
        subprocess.run(['ffmpeg', '-v', 'warning', '-y', '-i', main_video, 
                       '-c', 'copy', output_path])
        return output_path
    
    return concat_videos_filter(videos, output_path, normalize, show_progress=show_progress)


def add_fade_transition(
    input_path: str,
    output_path: str,
    fade_in_duration: float = 0.5,
    fade_out_duration: float = 0.5,
    show_progress: bool = True
) -> str:
    """
    Add fade in/out transitions to video.
    """
    # Get video duration
    info = get_video_info(input_path)
    duration = float(info.get("format", {}).get("duration", 0))
    
    fade_out_start = duration - fade_out_duration
    
    vf = (
        f"fade=t=in:st=0:d={fade_in_duration},"
        f"fade=t=out:st={fade_out_start}:d={fade_out_duration}"
    )
    
    af = (
        f"afade=t=in:st=0:d={fade_in_duration},"
        f"afade=t=out:st={fade_out_start}:d={fade_out_duration}"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vf', vf,
        '-af', af,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
        '-c:a', 'aac', '-b:a', '192k',
        output_path
    ]
    
    if show_progress:
        print(f"Adding fade transitions (in: {fade_in_duration}s, out: {fade_out_duration}s)...")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add fades: {result.stderr}")
    
    return output_path


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Concatenate videos with intro/outro")
    parser.add_argument("main", help="Main video file")
    parser.add_argument("-o", "--output", required=True, help="Output file path")
    parser.add_argument("--intro", help="Intro video file")
    parser.add_argument("--outro", help="Outro video file")
    parser.add_argument("--fade-in", type=float, default=0,
                        help="Fade in duration in seconds")
    parser.add_argument("--fade-out", type=float, default=0,
                        help="Fade out duration in seconds")
    parser.add_argument("--no-normalize", action="store_true",
                        help="Skip normalization (faster if formats match)")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    args = parser.parse_args()
    
    try:
        # Add intro/outro
        result = add_intro_outro(
            args.main,
            args.output,
            intro=args.intro,
            outro=args.outro,
            normalize=not args.no_normalize,
            show_progress=not args.quiet
        )
        
        # Add fades if requested
        if args.fade_in > 0 or args.fade_out > 0:
            with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as tmp:
                tmp_path = tmp.name
            
            os.rename(result, tmp_path)
            add_fade_transition(
                tmp_path,
                args.output,
                args.fade_in,
                args.fade_out,
                not args.quiet
            )
            os.unlink(tmp_path)
        
        if not args.quiet:
            # Get output info
            info = get_video_info(args.output)
            fmt = info.get("format", {})
            
            print("\n" + "=" * 50)
            print("CONCATENATION COMPLETE")
            print("=" * 50)
            print(f"Output: {args.output}")
            print(f"Duration: {float(fmt.get('duration', 0)):.1f}s")
            print(f"Size: {int(fmt.get('size', 0)) / (1024*1024):.1f} MB")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
