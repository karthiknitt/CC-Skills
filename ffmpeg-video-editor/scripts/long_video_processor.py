#!/usr/bin/env python3
"""
Long Video Processor - Process long videos in chunks with progress tracking.
Handles memory efficiently and saves partial progress on failure.
"""

import subprocess
import sys
import os
import json
import tempfile
import time
from pathlib import Path
from typing import Callable, Optional, List, Dict, Any
from datetime import datetime, timedelta


CHECKPOINT_FILE = "processing_checkpoint.json"


def get_video_duration(input_path: str) -> float:
    """Get video duration in seconds."""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 0))


def format_duration(seconds: float) -> str:
    """Format seconds as HH:MM:SS."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def estimate_completion(
    start_time: float,
    chunks_done: int,
    total_chunks: int
) -> str:
    """Estimate time to completion."""
    if chunks_done == 0:
        return "Calculating..."
    
    elapsed = time.time() - start_time
    time_per_chunk = elapsed / chunks_done
    remaining_chunks = total_chunks - chunks_done
    remaining_time = time_per_chunk * remaining_chunks
    
    eta = datetime.now() + timedelta(seconds=remaining_time)
    return f"{format_duration(remaining_time)} (ETA: {eta.strftime('%H:%M:%S')})"


def save_checkpoint(
    checkpoint_path: str,
    input_path: str,
    chunks_completed: List[str],
    total_chunks: int,
    operation: str,
    params: Dict[str, Any]
) -> None:
    """Save processing checkpoint for recovery."""
    checkpoint = {
        "input_path": input_path,
        "chunks_completed": chunks_completed,
        "total_chunks": total_chunks,
        "operation": operation,
        "params": params,
        "timestamp": datetime.now().isoformat()
    }
    with open(checkpoint_path, 'w') as f:
        json.dump(checkpoint, f, indent=2)


def load_checkpoint(checkpoint_path: str) -> Optional[Dict[str, Any]]:
    """Load existing checkpoint if available."""
    if not os.path.exists(checkpoint_path):
        return None
    
    try:
        with open(checkpoint_path, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def split_video_into_chunks(
    input_path: str,
    output_dir: str,
    chunk_duration: int = 600,
    show_progress: bool = True
) -> List[str]:
    """
    Split video into chunks for processing.
    
    Args:
        input_path: Source video path
        output_dir: Directory for chunk files
        chunk_duration: Chunk duration in seconds (default 10 min)
        show_progress: Show progress
    
    Returns:
        List of chunk file paths
    """
    total_duration = get_video_duration(input_path)
    num_chunks = int(total_duration / chunk_duration) + 1
    
    chunk_files = []
    
    for i in range(num_chunks):
        start_time = i * chunk_duration
        
        if show_progress:
            print(f"Extracting chunk {i+1}/{num_chunks} "
                  f"({format_duration(start_time)} - {format_duration(start_time + chunk_duration)})")
        
        chunk_file = os.path.join(output_dir, f"chunk_{i:04d}.mp4")
        
        cmd = [
            'ffmpeg', '-v', 'warning', '-y',
            '-ss', str(start_time),
            '-i', input_path,
            '-t', str(chunk_duration),
            '-c', 'copy',
            '-avoid_negative_ts', 'make_zero',
            chunk_file
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to extract chunk {i}: {result.stderr}")
        
        chunk_files.append(chunk_file)
    
    return chunk_files


def concatenate_chunks(
    chunk_files: List[str],
    output_path: str,
    show_progress: bool = True
) -> str:
    """Concatenate processed chunks back together."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for chunk in chunk_files:
            escaped = chunk.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")
        concat_file = f.name
    
    try:
        if show_progress:
            print(f"Concatenating {len(chunk_files)} processed chunks...")
        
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
    finally:
        os.unlink(concat_file)
    
    return output_path


def process_long_video(
    input_path: str,
    output_path: str,
    process_func: Callable[[str, str], str],
    chunk_duration: int = 600,
    checkpoint_dir: Optional[str] = None,
    resume: bool = True,
    show_progress: bool = True
) -> Dict[str, Any]:
    """
    Process a long video in chunks with progress tracking.
    
    Args:
        input_path: Source video path
        output_path: Final output path
        process_func: Function(input, output) -> output to apply to each chunk
        chunk_duration: Chunk duration in seconds
        checkpoint_dir: Directory for checkpoints (None = temp)
        resume: Whether to resume from checkpoint
        show_progress: Show progress
    
    Returns:
        Processing summary
    """
    total_duration = get_video_duration(input_path)
    
    if total_duration <= chunk_duration * 1.5:
        # Video is short enough to process directly
        if show_progress:
            print("Video is short enough for direct processing...")
        process_func(input_path, output_path)
        return {
            "method": "direct",
            "duration": total_duration,
            "chunks": 1
        }
    
    # Use temp directory if no checkpoint dir specified
    use_temp = checkpoint_dir is None
    if use_temp:
        temp_dir = tempfile.mkdtemp(prefix="video_process_")
        checkpoint_dir = temp_dir
    else:
        Path(checkpoint_dir).mkdir(parents=True, exist_ok=True)
        temp_dir = None
    
    checkpoint_path = os.path.join(checkpoint_dir, CHECKPOINT_FILE)
    
    try:
        # Check for existing checkpoint
        checkpoint = None
        if resume:
            checkpoint = load_checkpoint(checkpoint_path)
            if checkpoint and checkpoint.get("input_path") == str(Path(input_path).resolve()):
                if show_progress:
                    print(f"Resuming from checkpoint: {len(checkpoint['chunks_completed'])} chunks done")
        
        # Split into chunks
        chunks_dir = os.path.join(checkpoint_dir, "chunks")
        processed_dir = os.path.join(checkpoint_dir, "processed")
        Path(chunks_dir).mkdir(exist_ok=True)
        Path(processed_dir).mkdir(exist_ok=True)
        
        if show_progress:
            print(f"Video duration: {format_duration(total_duration)}")
            print(f"Chunk size: {format_duration(chunk_duration)}")
        
        # Split video
        if checkpoint and os.path.exists(chunks_dir) and os.listdir(chunks_dir):
            chunk_files = sorted([
                os.path.join(chunks_dir, f) 
                for f in os.listdir(chunks_dir) 
                if f.endswith('.mp4')
            ])
            if show_progress:
                print(f"Using existing {len(chunk_files)} chunks")
        else:
            chunk_files = split_video_into_chunks(
                input_path, chunks_dir, chunk_duration, show_progress
            )
        
        # Process each chunk
        processed_chunks = []
        completed_indices = set()
        
        if checkpoint:
            for p in checkpoint.get("chunks_completed", []):
                if os.path.exists(p):
                    processed_chunks.append(p)
                    # Extract index from filename
                    idx = int(Path(p).stem.split('_')[1])
                    completed_indices.add(idx)
        
        start_time = time.time()
        
        for i, chunk_file in enumerate(chunk_files):
            if i in completed_indices:
                if show_progress:
                    print(f"Chunk {i+1}/{len(chunk_files)}: Already processed")
                continue
            
            processed_chunk = os.path.join(processed_dir, f"processed_{i:04d}.mp4")
            
            if show_progress:
                eta = estimate_completion(start_time, len(processed_chunks), len(chunk_files))
                print(f"\nProcessing chunk {i+1}/{len(chunk_files)} | ETA: {eta}")
            
            try:
                process_func(chunk_file, processed_chunk)
                processed_chunks.append(processed_chunk)
                
                # Save checkpoint after each chunk
                save_checkpoint(
                    checkpoint_path,
                    str(Path(input_path).resolve()),
                    processed_chunks,
                    len(chunk_files),
                    "custom",
                    {}
                )
                
            except Exception as e:
                print(f"\n⚠️  Error processing chunk {i+1}: {e}")
                print(f"Checkpoint saved. Resume with same parameters to continue.")
                raise
        
        # Concatenate processed chunks
        if show_progress:
            print(f"\nAll {len(chunk_files)} chunks processed successfully!")
        
        concatenate_chunks(processed_chunks, output_path, show_progress)
        
        # Cleanup checkpoint on success
        if os.path.exists(checkpoint_path):
            os.unlink(checkpoint_path)
        
        elapsed = time.time() - start_time
        
        return {
            "method": "chunked",
            "duration": total_duration,
            "chunks": len(chunk_files),
            "processing_time": elapsed,
            "output_path": output_path
        }
        
    finally:
        # Cleanup temp directory if we created one
        if temp_dir and os.path.exists(temp_dir):
            import shutil
            # Only cleanup if processing completed successfully
            if os.path.exists(output_path):
                shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    """CLI interface - demonstrates chunked processing."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Process long videos in chunks")
    parser.add_argument("input", help="Input video file")
    parser.add_argument("-o", "--output", required=True, help="Output file")
    parser.add_argument("-c", "--chunk-duration", type=int, default=600,
                        help="Chunk duration in seconds (default: 600)")
    parser.add_argument("--checkpoint-dir", help="Directory for checkpoints")
    parser.add_argument("--no-resume", action="store_true",
                        help="Don't resume from checkpoint")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="Suppress progress output")
    
    # Simple processing options for demo
    parser.add_argument("--normalize-audio", action="store_true",
                        help="Normalize audio in each chunk")
    
    args = parser.parse_args()
    
    def simple_process(input_path: str, output_path: str) -> str:
        """Simple processing function for demonstration."""
        cmd = ['ffmpeg', '-v', 'warning', '-y', '-i', input_path]
        
        if args.normalize_audio:
            cmd.extend(['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11'])
        
        cmd.extend([
            '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
            '-c:a', 'aac', '-b:a', '192k',
            output_path
        ])
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Processing failed: {result.stderr}")
        
        return output_path
    
    try:
        result = process_long_video(
            args.input,
            args.output,
            simple_process,
            chunk_duration=args.chunk_duration,
            checkpoint_dir=args.checkpoint_dir,
            resume=not args.no_resume,
            show_progress=not args.quiet
        )
        
        if not args.quiet:
            print("\n" + "=" * 50)
            print("PROCESSING COMPLETE")
            print("=" * 50)
            print(f"Method: {result['method']}")
            print(f"Duration: {format_duration(result['duration'])}")
            print(f"Chunks: {result['chunks']}")
            if 'processing_time' in result:
                print(f"Processing time: {format_duration(result['processing_time'])}")
            print(f"Output: {result.get('output_path', args.output)}")
    
    except KeyboardInterrupt:
        print("\n\nProcessing interrupted. Checkpoint saved for resume.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
