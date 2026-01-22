#!/usr/bin/env python3
"""
Text Overlay - Add watermarks, lower-thirds, and text overlays to video.
Supports positioning, styling, and animation.
"""

import subprocess
import sys
from pathlib import Path
from typing import Optional
import json


def get_video_info(input_path: str) -> dict:
    """Get video info."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_streams', '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(result.stdout)


def escape_text_for_ffmpeg(text: str) -> str:
    """Escape special characters for FFmpeg drawtext filter."""
    text = text.replace("\\", "\\\\")
    text = text.replace("'", "\\'")
    text = text.replace(":", "\\:")
    text = text.replace("%", "\\%")
    return text


# Position presets (x, y expressions for FFmpeg)
POSITION_PRESETS = {
    "top-left": ("20", "20"),
    "top-center": ("(w-tw)/2", "20"),
    "top-right": ("w-tw-20", "20"),
    "center": ("(w-tw)/2", "(h-th)/2"),
    "bottom-left": ("20", "h-th-20"),
    "bottom-center": ("(w-tw)/2", "h-th-60"),
    "bottom-right": ("w-tw-20", "h-th-20"),
    "lower-third": ("(w-tw)/2", "h-th-100"),
}


def add_text_overlay(
    input_path: str,
    output_path: str,
    text: str,
    position: str = "bottom-center",
    font_size: int = 36,
    font_color: str = "white",
    bg_color: Optional[str] = "black@0.5",
    font_file: Optional[str] = None,
    start_time: Optional[float] = None,
    duration: Optional[float] = None,
    fade_in: float = 0,
    fade_out: float = 0,
    show_progress: bool = True
) -> str:
    """
    Add text overlay to video.
    
    Args:
        input_path: Source video path
        output_path: Output path
        text: Text to overlay
        position: Position preset or "x,y" coordinates
        font_size: Font size in pixels
        font_color: Font color
        bg_color: Background box color (None for no background)
        font_file: Path to font file
        start_time: When to show text (None = start of video)
        duration: How long to show (None = entire video)
        fade_in: Fade in duration
        fade_out: Fade out duration
        show_progress: Show progress
    
    Returns:
        Output path
    """
    escaped_text = escape_text_for_ffmpeg(text)
    
    # Get position
    if position in POSITION_PRESETS:
        x, y = POSITION_PRESETS[position]
    elif "," in position:
        x, y = position.split(",")
    else:
        x, y = POSITION_PRESETS["bottom-center"]
    
    # Build drawtext filter parts
    filter_parts = [
        f"text='{escaped_text}'",
        f"fontsize={font_size}",
        f"fontcolor={font_color}",
        f"x={x}",
        f"y={y}"
    ]
    
    # Add background box
    if bg_color:
        filter_parts.extend([
            "box=1",
            f"boxcolor={bg_color}",
            "boxborderw=10"
        ])
    
    # Add font file if specified
    if font_file:
        escaped_font = font_file.replace('\\', '/').replace(':', '\\:')
        filter_parts.append(f"fontfile='{escaped_font}'")
    
    # Add timing controls
    enable_parts = []
    if start_time is not None:
        enable_parts.append(f"gte(t,{start_time})")
    if duration is not None and start_time is not None:
        end_time = start_time + duration
        enable_parts.append(f"lt(t,{end_time})")
    
    if enable_parts:
        filter_parts.append(f"enable='{' * '.join(enable_parts)}'")
    
    # Add fade effects
    if fade_in > 0:
        st = start_time or 0
        filter_parts.append(f"alpha='if(lt(t,{st}),0,if(lt(t,{st + fade_in}),(t-{st})/{fade_in},1))'")
    
    drawtext = f"drawtext={':'.join(filter_parts)}"
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vf', drawtext,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
        '-c:a', 'copy',
        output_path
    ]
    
    if show_progress:
        print(f"Adding text overlay: '{text}'")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add text: {result.stderr}")
    
    return output_path


def add_watermark(
    input_path: str,
    output_path: str,
    text: str,
    position: str = "bottom-right",
    font_size: int = 24,
    opacity: float = 0.5,
    show_progress: bool = True
) -> str:
    """
    Add a watermark to video.
    
    Args:
        input_path: Source video path
        output_path: Output path
        text: Watermark text
        position: Position preset
        font_size: Font size
        opacity: Watermark opacity (0-1)
        show_progress: Show progress
    
    Returns:
        Output path
    """
    return add_text_overlay(
        input_path,
        output_path,
        text,
        position=position,
        font_size=font_size,
        font_color=f"white@{opacity}",
        bg_color=None,
        show_progress=show_progress
    )


def add_lower_third(
    input_path: str,
    output_path: str,
    title: str,
    subtitle: Optional[str] = None,
    start_time: float = 0,
    duration: float = 5,
    title_size: int = 36,
    subtitle_size: int = 24,
    bg_color: str = "black@0.7",
    show_progress: bool = True
) -> str:
    """
    Add a lower-third title card.
    
    Args:
        input_path: Source video path
        output_path: Output path
        title: Main title text
        subtitle: Optional subtitle
        start_time: When to show
        duration: How long to show
        title_size: Title font size
        subtitle_size: Subtitle font size
        bg_color: Background color
        show_progress: Show progress
    
    Returns:
        Output path
    """
    escaped_title = escape_text_for_ffmpeg(title)
    
    # Build filter for title
    enable_expr = f"between(t,{start_time},{start_time + duration})"
    
    filters = []
    
    # Title
    title_filter = (
        f"drawtext=text='{escaped_title}':"
        f"fontsize={title_size}:fontcolor=white:"
        f"x=(w-tw)/2:y=h-120:"
        f"box=1:boxcolor={bg_color}:boxborderw=15:"
        f"enable='{enable_expr}'"
    )
    filters.append(title_filter)
    
    # Subtitle
    if subtitle:
        escaped_subtitle = escape_text_for_ffmpeg(subtitle)
        subtitle_filter = (
            f"drawtext=text='{escaped_subtitle}':"
            f"fontsize={subtitle_size}:fontcolor=white@0.9:"
            f"x=(w-tw)/2:y=h-70:"
            f"enable='{enable_expr}'"
        )
        filters.append(subtitle_filter)
    
    vf = ",".join(filters)
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-vf', vf,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
        '-c:a', 'copy',
        output_path
    ]
    
    if show_progress:
        print(f"Adding lower-third: '{title}'")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add lower-third: {result.stderr}")
    
    return output_path


def add_image_watermark(
    input_path: str,
    output_path: str,
    watermark_image: str,
    position: str = "bottom-right",
    scale: float = 0.15,
    opacity: float = 0.5,
    show_progress: bool = True
) -> str:
    """
    Add an image watermark (logo) to video.
    
    Args:
        input_path: Source video path
        output_path: Output path
        watermark_image: Path to watermark image
        position: Position preset
        scale: Scale relative to video width
        opacity: Watermark opacity
        show_progress: Show progress
    
    Returns:
        Output path
    """
    # Position expressions for overlay
    positions = {
        "top-left": ("20", "20"),
        "top-right": ("W-w-20", "20"),
        "bottom-left": ("20", "H-h-20"),
        "bottom-right": ("W-w-20", "H-h-20"),
        "center": ("(W-w)/2", "(H-h)/2"),
    }
    
    x, y = positions.get(position, positions["bottom-right"])
    
    filter_complex = (
        f"[1:v]scale=iw*{scale}:-1,format=rgba,"
        f"colorchannelmixer=aa={opacity}[watermark];"
        f"[0:v][watermark]overlay={x}:{y}"
    )
    
    cmd = [
        'ffmpeg', '-v', 'warning', '-y',
        '-i', input_path,
        '-i', watermark_image,
        '-filter_complex', filter_complex,
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
        '-c:a', 'copy',
        output_path
    ]
    
    if show_progress:
        print(f"Adding image watermark from: {watermark_image}")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to add watermark: {result.stderr}")
    
    return output_path


def main():
    """CLI interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Add text overlays to video")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("-o", "--output", required=True, help="Output file path")
    parser.add_argument("-t", "--text", help="Text to overlay")
    parser.add_argument("-p", "--position", default="bottom-center",
                        help="Position: top-left, top-center, top-right, center, "
                             "bottom-left, bottom-center, bottom-right, lower-third, or x,y")
    parser.add_argument("-s", "--size", type=int, default=36, help="Font size")
    parser.add_argument("--color", default="white", help="Font color")
    parser.add_argument("--bg", default="black@0.5", help="Background color (empty for none)")
    parser.add_argument("--start", type=float, help="Start time in seconds")
    parser.add_argument("--duration", type=float, help="Duration in seconds")
    
    # Preset modes
    parser.add_argument("--watermark", action="store_true", help="Add as watermark")
    parser.add_argument("--lower-third", action="store_true", help="Add as lower-third")
    parser.add_argument("--subtitle", help="Subtitle for lower-third")
    parser.add_argument("--image", help="Image file for image watermark")
    parser.add_argument("--opacity", type=float, default=0.5, help="Opacity for watermark")
    
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress progress")
    
    args = parser.parse_args()
    
    try:
        if args.image:
            result = add_image_watermark(
                args.input, args.output, args.image,
                args.position, opacity=args.opacity,
                show_progress=not args.quiet
            )
        elif args.lower_third and args.text:
            result = add_lower_third(
                args.input, args.output, args.text,
                subtitle=args.subtitle,
                start_time=args.start or 0,
                duration=args.duration or 5,
                show_progress=not args.quiet
            )
        elif args.watermark and args.text:
            result = add_watermark(
                args.input, args.output, args.text,
                position=args.position,
                font_size=args.size,
                opacity=args.opacity,
                show_progress=not args.quiet
            )
        elif args.text:
            result = add_text_overlay(
                args.input, args.output, args.text,
                position=args.position,
                font_size=args.size,
                font_color=args.color,
                bg_color=args.bg if args.bg else None,
                start_time=args.start,
                duration=args.duration,
                show_progress=not args.quiet
            )
        else:
            print("Error: --text or --image required", file=sys.stderr)
            sys.exit(1)
        
        if not args.quiet:
            print(f"Output: {result}")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
