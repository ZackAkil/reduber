#!/usr/bin/env python3
"""
Example usage of the video redubbing script
"""

from redub import VideoRedubber

def main():
    # Initialize the redubber
    redubber = VideoRedubber()
    
    # Example 1: Redub with custom text
    print("Example 1: Redubbing with custom text")
    redubber.redub_with_text(
        video_path="input_video.mp4",
        text="Hello, this is a redubbed video using Google Cloud Text-to-Speech. The voice you hear has been synthesized artificially.",
        output_path="output_custom_text.mp4",
        voice_name="en-US-Neural2-C",  # Female voice
        language_code="en-US",
        speaking_rate=1.0
    )
    
    # Example 2: Redub with different voice
    print("\nExample 2: Redubbing with male voice")
    redubber.redub_with_text(
        video_path="input_video.mp4",
        text="This version uses a different voice. You can choose from many different voices and languages.",
        output_path="output_male_voice.mp4",
        voice_name="en-US-Neural2-D",  # Male voice
        language_code="en-US",
        speaking_rate=0.9  # Slightly slower
    )
    
    # Example 3: Auto-transcribe and redub
    print("\nExample 3: Auto-transcribe original audio and redub")
    redubber.redub_with_transcript(
        video_path="input_video.mp4",
        output_path="output_auto_transcribe.mp4",
        voice_name="en-US-Neural2-F",  # Different female voice
        language_code="en-US",
        speaking_rate=1.1  # Slightly faster
    )
    
    # Example 4: List available voices
    print("\nExample 4: Listing available voices")
    redubber.list_available_voices("en-US")
    
    # Example 5: Redub with text from file
    print("\nExample 5: Redubbing with text from file")
    # Create a sample transcript file
    with open("transcript.txt", "w") as f:
        f.write("This is text loaded from a file. You can prepare your scripts in advance and use them for redubbing.")
    
    redubber.redub_with_text(
        video_path="input_video.mp4",
        text=open("transcript.txt").read(),
        output_path="output_from_file.mp4",
        voice_name="en-US-Neural2-A",
        language_code="en-US"
    )

if __name__ == "__main__":
    main()