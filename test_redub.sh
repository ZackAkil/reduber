#!/bin/bash

echo "Creating test video with audio..."
# Create a simple test video using ffmpeg
ffmpeg -f lavfi -i testsrc=duration=5:size=320x240:rate=30 -f lavfi -i "sine=frequency=1000:duration=5" -pix_fmt yuv420p test_input.mp4 -y

echo "Testing redubbing with custom text..."
python3 redub.py test_input.mp4 output_test.mp4 --text "Hello, this is a test of the redubbing system using Google Cloud Text to Speech"

echo "Testing different voice..."
python3 redub.py test_input.mp4 output_male.mp4 --text "This is using a different voice" --voice "en-US-Neural2-D"

echo "Done! Check output_test.mp4 and output_male.mp4"