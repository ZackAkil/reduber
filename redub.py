#!/usr/bin/env python3
"""
Video Redubbing Script using Google Cloud Text-to-Speech
Replaces audio in video files with synthesized speech
"""

import argparse
import os
import tempfile
from typing import Optional, List, Tuple
import subprocess
import json

from google.cloud import texttospeech
from google.cloud import speech_v1
from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip
import pydub
from pydub import AudioSegment


class VideoRedubber:
    """Handles video redubbing with Google Cloud TTS"""
    
    def __init__(self):
        # Initialize Google Cloud clients
        # Will use default credentials and project from gcloud config
        self.tts_client = texttospeech.TextToSpeechClient()
        self.speech_client = speech_v1.SpeechClient()
        
    def extract_audio(self, video_path: str, output_path: str) -> str:
        """Extract audio from video file"""
        print(f"Extracting audio from {video_path}...")
        video = VideoFileClip(video_path)
        audio = video.audio
        audio.write_audiofile(output_path, logger=None)
        video.close()
        return output_path
    
    def transcribe_audio(self, audio_path: str, language_code: str = "en-US") -> List[dict]:
        """Transcribe audio to text using Google Cloud Speech-to-Text"""
        print(f"Transcribing audio from {audio_path}...")
        
        # Convert audio to WAV format for Speech-to-Text
        audio_segment = AudioSegment.from_file(audio_path)
        duration_seconds = len(audio_segment) / 1000
        
        wav_path = audio_path.replace(os.path.splitext(audio_path)[1], ".wav")
        # Export with proper sample rate and convert to mono
        audio_segment = audio_segment.set_frame_rate(16000)
        audio_segment = audio_segment.set_channels(1)  # Convert to mono
        
        # Check if we need to use long running recognize
        if duration_seconds > 59:
            print(f"Audio is {duration_seconds:.1f} seconds, using long-running recognition...")
            return self.transcribe_long_audio(audio_segment, wav_path, language_code)
        
        audio_segment.export(wav_path, format="wav")
        
        # Read audio file
        with open(wav_path, "rb") as audio_file:
            content = audio_file.read()
        
        # Configure recognition
        audio = speech_v1.RecognitionAudio(content=content)
        config = speech_v1.RecognitionConfig(
            encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=16000,
            language_code=language_code,
            enable_word_time_offsets=True,
            enable_automatic_punctuation=True
        )
        
        try:
            # Perform transcription
            response = self.speech_client.recognize(config=config, audio=audio)
            
            # Extract words with timestamps
            words_with_timing = []
            for result in response.results:
                for word in result.alternatives[0].words:
                    words_with_timing.append({
                        'word': word.word,
                        'start_time': word.start_time.total_seconds(),
                        'end_time': word.end_time.total_seconds()
                    })
        except Exception as e:
            print(f"Transcription error: {e}")
            print("Using fallback text...")
            words_with_timing = [{'word': 'Unable to transcribe audio. Please provide text manually.', 'start_time': 0, 'end_time': 1}]
        
        # Clean up temporary WAV file
        if os.path.exists(wav_path):
            os.remove(wav_path)
        
        return words_with_timing
    
    def transcribe_long_audio(self, audio_segment, wav_path: str, language_code: str = "en-US") -> List[dict]:
        """Transcribe long audio using chunking approach"""
        print("Using chunking approach for long audio transcription...")
        
        # Export the full audio to WAV
        audio_segment.export(wav_path, format="wav")
        
        # Chunk size: 55 seconds (safely under 60 second limit)
        chunk_duration_ms = 55000  # 55 seconds per chunk
        total_duration_ms = len(audio_segment)
        
        all_transcripts = []
        chunk_offset = 0
        chunk_num = 0
        
        while chunk_offset < total_duration_ms:
            chunk_num += 1
            chunk_end = min(chunk_offset + chunk_duration_ms, total_duration_ms)
            
            print(f"Processing chunk {chunk_num} ({chunk_offset/1000:.1f}s - {chunk_end/1000:.1f}s)...")
            
            # Extract chunk
            chunk = audio_segment[chunk_offset:chunk_end]
            
            # Export chunk to temporary file
            chunk_wav = wav_path.replace('.wav', f'_chunk{chunk_num}.wav')
            chunk.export(chunk_wav, format="wav")
            
            try:
                # Read chunk file
                with open(chunk_wav, "rb") as audio_file:
                    content = audio_file.read()
                
                # Configure recognition
                audio = speech_v1.RecognitionAudio(content=content)
                config = speech_v1.RecognitionConfig(
                    encoding=speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
                    sample_rate_hertz=16000,
                    language_code=language_code,
                    enable_automatic_punctuation=True
                )
                
                # Perform transcription on chunk
                response = self.speech_client.recognize(config=config, audio=audio)
                
                # Extract transcript from chunk
                for result in response.results:
                    if result.alternatives:
                        transcript = result.alternatives[0].transcript
                        if transcript:
                            all_transcripts.append(transcript)
                            print(f"  Chunk {chunk_num} transcript: {transcript[:100]}...")
                
            except Exception as e:
                print(f"  Error transcribing chunk {chunk_num}: {e}")
            
            finally:
                # Clean up chunk file
                if os.path.exists(chunk_wav):
                    os.remove(chunk_wav)
            
            # Move to next chunk
            chunk_offset = chunk_end
        
        # Combine all transcripts
        full_transcript = " ".join(all_transcripts)
        
        if full_transcript:
            print(f"\nFull transcript ({len(full_transcript)} characters):")
            print(f"{full_transcript[:500]}...")
            
            # Convert to word list with estimated timing
            words = full_transcript.split()
            words_with_timing = []
            for i, word in enumerate(words):
                words_with_timing.append({
                    'word': word,
                    'start_time': i * 0.3,  # Estimate timing
                    'end_time': (i + 1) * 0.3
                })
        else:
            print("No transcript generated.")
            words_with_timing = [{'word': 'Unable to transcribe long audio. Please provide text manually.', 'start_time': 0, 'end_time': 1}]
        
        # Clean up main WAV file
        if os.path.exists(wav_path):
            os.remove(wav_path)
        
        return words_with_timing
    
    def synthesize_speech(self, 
                         text: str, 
                         output_path: str,
                         voice_name: str = "en-US-Neural2-C",
                         language_code: str = "en-US",
                         speaking_rate: float = 1.0,
                         pitch: float = 0.0) -> str:
        """Synthesize speech using Google Cloud Text-to-Speech"""
        print(f"Synthesizing speech: '{text[:50]}...'")
        
        # Set up synthesis input
        synthesis_input = texttospeech.SynthesisInput(text=text)
        
        # Configure voice
        voice = texttospeech.VoiceSelectionParams(
            language_code=language_code,
            name=voice_name
        )
        
        # Configure audio
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3,
            speaking_rate=speaking_rate,
            pitch=pitch
        )
        
        # Perform synthesis
        response = self.tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        # Save audio
        with open(output_path, "wb") as out:
            out.write(response.audio_content)
        
        return output_path
    
    def replace_audio(self, video_path: str, new_audio_path: str, output_path: str):
        """Replace audio track in video with new audio"""
        print(f"Replacing audio in video...")
        
        # Load video and new audio
        video = VideoFileClip(video_path)
        new_audio = AudioFileClip(new_audio_path)
        
        # Adjust audio duration to match video if needed
        if new_audio.duration > video.duration:
            new_audio = new_audio.subclipped(0, video.duration)
        elif new_audio.duration < video.duration:
            # Loop or pad audio if it's shorter than video
            silence_duration = video.duration - new_audio.duration
            silence = AudioSegment.silent(duration=int(silence_duration * 1000))
            
            # Convert to temporary file
            temp_padded = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
            audio_segment = AudioSegment.from_file(new_audio_path)
            padded_audio = audio_segment + silence
            padded_audio.export(temp_padded, format="mp3")
            new_audio = AudioFileClip(temp_padded)
        
        # Set new audio
        final_video = video.with_audio(new_audio)
        
        # Write output
        final_video.write_videofile(output_path, codec='libx264', audio_codec='aac')
        
        # Clean up
        video.close()
        new_audio.close()
        final_video.close()
    
    def redub_with_text(self, 
                       video_path: str,
                       text: str,
                       output_path: str,
                       voice_name: str = "en-US-Neural2-C",
                       language_code: str = "en-US",
                       speaking_rate: float = 1.0):
        """Redub video with provided text"""
        print(f"Starting redubbing process...")
        
        # Check if text is too long for TTS (5000 byte limit)
        if len(text.encode('utf-8')) > 4900:  # Leave some margin
            print(f"Text is too long ({len(text.encode('utf-8'))} bytes), using chunked synthesis...")
            temp_audio = self.synthesize_long_speech(
                text=text,
                voice_name=voice_name,
                language_code=language_code,
                speaking_rate=speaking_rate
            )
        else:
            # Create temporary audio file
            temp_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
            
            # Synthesize speech
            self.synthesize_speech(
                text=text,
                output_path=temp_audio,
                voice_name=voice_name,
                language_code=language_code,
                speaking_rate=speaking_rate
            )
        
        try:
            # Replace audio in video
            self.replace_audio(video_path, temp_audio, output_path)
            
            print(f"✓ Redubbing complete! Output saved to: {output_path}")
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_audio):
                os.remove(temp_audio)
    
    def synthesize_long_speech(self, 
                              text: str,
                              voice_name: str = "en-US-Neural2-C",
                              language_code: str = "en-US",
                              speaking_rate: float = 1.0) -> str:
        """Synthesize long text by chunking it"""
        import re
        
        # Split text into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Group sentences into chunks under 4900 bytes
        chunks = []
        current_chunk = []
        current_size = 0
        
        for sentence in sentences:
            sentence_size = len(sentence.encode('utf-8'))
            if current_size + sentence_size > 4900 and current_chunk:
                # Save current chunk and start new one
                chunks.append(' '.join(current_chunk))
                current_chunk = [sentence]
                current_size = sentence_size
            else:
                current_chunk.append(sentence)
                current_size += sentence_size
        
        # Add last chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        print(f"Split text into {len(chunks)} chunks for synthesis")
        
        # Synthesize each chunk
        audio_chunks = []
        for i, chunk in enumerate(chunks):
            print(f"Synthesizing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...")
            chunk_audio = tempfile.NamedTemporaryFile(suffix=f"_chunk{i}.mp3", delete=False).name
            self.synthesize_speech(
                text=chunk,
                output_path=chunk_audio,
                voice_name=voice_name,
                language_code=language_code,
                speaking_rate=speaking_rate
            )
            audio_chunks.append(chunk_audio)
        
        # Combine audio chunks
        print("Combining audio chunks...")
        combined = AudioSegment.empty()
        for chunk_path in audio_chunks:
            chunk_audio = AudioSegment.from_mp3(chunk_path)
            combined += chunk_audio
            os.remove(chunk_path)  # Clean up chunk
        
        # Save combined audio
        final_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
        combined.export(final_audio, format="mp3")
        
        return final_audio
    
    def redub_with_transcript(self,
                            video_path: str,
                            output_path: str,
                            transcript_path: Optional[str] = None,
                            voice_name: str = "en-US-Neural2-C",
                            language_code: str = "en-US",
                            speaking_rate: float = 1.0):
        """Redub video using original transcript or provided transcript file"""
        
        if transcript_path and os.path.exists(transcript_path):
            # Read transcript from file
            with open(transcript_path, 'r') as f:
                text = f.read()
        else:
            # Extract and transcribe original audio
            temp_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
            try:
                self.extract_audio(video_path, temp_audio)
                words = self.transcribe_audio(temp_audio, language_code)
                
                # Check if transcription failed
                if len(words) == 1 and words[0]['word'] == 'Unable to transcribe audio. Please provide text manually.':
                    print("\n❌ Transcription failed. Please either:")
                    print("   1. Enable the Speech-to-Text API in your Google Cloud project")
                    print("   2. Provide the transcript text using --text or --text-file")
                    print("   3. Wait a few minutes if you just enabled the API")
                    return  # Exit early without continuing
                
                text = " ".join([w['word'] for w in words])
                print(f"Transcribed text: {text}")
            finally:
                if os.path.exists(temp_audio):
                    os.remove(temp_audio)
        
        # Redub with the text
        self.redub_with_text(
            video_path=video_path,
            text=text,
            output_path=output_path,
            voice_name=voice_name,
            language_code=language_code,
            speaking_rate=speaking_rate
        )
    
    def list_available_voices(self, language_code: str = "en-US"):
        """List available voices for a language"""
        print(f"Available voices for {language_code}:")
        
        request = texttospeech.ListVoicesRequest(language_code=language_code)
        voices = self.tts_client.list_voices(request=request)
        
        for voice in voices.voices:
            print(f"  - {voice.name}")
            print(f"    Gender: {texttospeech.SsmlVoiceGender(voice.ssml_gender).name}")
            print(f"    Natural sample rate: {voice.natural_sample_rate_hertz} Hz")
            print()


def main():
    parser = argparse.ArgumentParser(description="Redub video with Google Cloud Text-to-Speech")
    
    # Make video arguments optional when listing voices
    parser.add_argument("input_video", nargs='?', help="Path to input video file")
    parser.add_argument("output_video", nargs='?', help="Path to output video file")
    
    # Mode selection
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--text", help="Text to use for redubbing")
    mode_group.add_argument("--text-file", help="Path to text file for redubbing")
    mode_group.add_argument("--auto-transcribe", action="store_true", 
                           help="Automatically transcribe and redub with new voice")
    mode_group.add_argument("--list-voices", action="store_true",
                           help="List available voices and exit")
    
    # Voice settings
    parser.add_argument("--voice", default="en-US-Neural2-C",
                       help="Voice name (default: en-US-Neural2-C)")
    parser.add_argument("--language", default="en-US",
                       help="Language code (default: en-US)")
    parser.add_argument("--speaking-rate", type=float, default=1.0,
                       help="Speaking rate (0.25 to 4.0, default: 1.0)")
    parser.add_argument("--pitch", type=float, default=0.0,
                       help="Voice pitch (-20.0 to 20.0, default: 0.0)")
    
    args = parser.parse_args()
    
    # Initialize redubber
    redubber = VideoRedubber()
    
    # Handle list voices mode
    if args.list_voices:
        redubber.list_available_voices(args.language)
        return
    
    # Check required arguments for other modes
    if not args.input_video or not args.output_video:
        parser.error("input_video and output_video are required unless using --list-voices")
    
    # Handle different modes
    if args.text:
        redubber.redub_with_text(
            video_path=args.input_video,
            text=args.text,
            output_path=args.output_video,
            voice_name=args.voice,
            language_code=args.language,
            speaking_rate=args.speaking_rate
        )
    elif args.text_file:
        with open(args.text_file, 'r') as f:
            text = f.read()
        redubber.redub_with_text(
            video_path=args.input_video,
            text=text,
            output_path=args.output_video,
            voice_name=args.voice,
            language_code=args.language,
            speaking_rate=args.speaking_rate
        )
    elif args.auto_transcribe:
        redubber.redub_with_transcript(
            video_path=args.input_video,
            output_path=args.output_video,
            voice_name=args.voice,
            language_code=args.language,
            speaking_rate=args.speaking_rate
        )


if __name__ == "__main__":
    main()