"""
============================================================
ELASTIC DRIVER: Audio/Video Length Alignment
============================================================
Handles mismatched audio and video lengths using "Ping-Pong Looping."

If Audio > Video: Plays video forward → backward → forward until it matches.
If Video > Audio: Trims the video.

USAGE:
  python align_media_length.py --video driver_video.mp4 --audio ai_audio.wav --output ready_for_wav2lip.mp4

PREREQUISITES:
  pip install moviepy
============================================================
"""

from moviepy.editor import VideoFileClip, AudioFileClip, vfx, concatenate_videoclips
import argparse


def align_media_length(video_path, audio_path, output_path):
    """
    Aligns video length to match audio length.
    - If video is longer: trims it.
    - If video is shorter: ping-pong loops it until it matches.
    """
    # 1. Load the Files
    video = VideoFileClip(video_path)
    audio = AudioFileClip(audio_path)

    v_dur = video.duration
    a_dur = audio.duration

    print(f"Video: {v_dur:.1f}s | Audio: {a_dur:.1f}s")

    # CASE A: Video is too long (Easy) - Trim
    if v_dur > a_dur:
        print("Trimming video to match audio...")
        final_video = video.subclip(0, a_dur)

    # CASE B: Video is too short - Ping-Pong Loop
    else:
        print("Extending video (Ping-Pong Loop)...")
        clips = [video]
        current_dur = v_dur

        # Create a reversed version of the video
        video_reverse = video.fx(vfx.time_mirror)

        # Keep adding [Reverse -> Forward -> Reverse] until long enough
        while current_dur < a_dur:
            if len(clips) % 2 == 0:
                next_clip = video          # Forward
            else:
                next_clip = video_reverse   # Reverse

            clips.append(next_clip)
            current_dur += next_clip.duration

        # Stitch them together
        long_video = concatenate_videoclips(clips)

        # Trim the excess off the end
        final_video = long_video.subclip(0, a_dur)

    # 3. Merge and Save
    final_video = final_video.set_audio(audio)
    final_video.write_videofile(output_path, codec='libx264', audio_codec='aac')
    print(f"Saved aligned video to: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Align video length to audio length")
    parser.add_argument("--video", required=True, help="Path to video file")
    parser.add_argument("--audio", required=True, help="Path to audio file")
    parser.add_argument("--output", required=True, help="Output path for aligned video")
    args = parser.parse_args()

    align_media_length(args.video, args.audio, args.output)
