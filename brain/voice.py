"""
JARVIS Voice Pipeline
- STT: faster-whisper (local, free, offline)
- TTS: pyttsx3 (local, free) with option to upgrade to Piper
- Wake word: simple energy-based VAD to start (OpenWakeWord later)
"""

import os
import sys
import json
import threading
import queue

# ── TTS ──────────────────────────────────────────────────────────
def speak(text: str):
    """Convert text to speech and play it."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        # Find a deeper, more robotic voice
        voices = engine.getProperty('voices')
        for v in voices:
            if 'daniel' in v.name.lower() or 'alex' in v.name.lower():
                engine.setProperty('voice', v.id)
                break
        engine.setProperty('rate', 185)
        engine.setProperty('volume', 0.95)
        engine.say(text)
        engine.runAndWait()
    except ImportError:
        print(json.dumps({"type": "thinking", "text": "TTS not installed — run: pip3 install pyttsx3"}), flush=True)
    except Exception as e:
        print(json.dumps({"type": "thinking", "text": f"TTS error: {e}"}), flush=True)


# ── STT ──────────────────────────────────────────────────────────
def transcribe_audio(audio_path: str) -> str:
    """Transcribe audio file using faster-whisper."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(audio_path)
        return " ".join(s.text for s in segments).strip()
    except ImportError:
        return "[Whisper not installed — run: pip3 install faster-whisper]"
    except Exception as e:
        return f"[Transcription error: {e}]"


# ── MICROPHONE LISTENER ───────────────────────────────────────────
class VoiceListener:
    """
    Continuously listens for voice input.
    Uses sounddevice + webrtcvad for voice activity detection.
    Sends transcription to callback when speech detected.
    """

    def __init__(self, on_speech):
        self.on_speech = on_speech
        self.running = False
        self._thread = None

    def start(self):
        self.running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        print(json.dumps({"type": "thinking", "text": "Voice listener armed — speak naturally"}), flush=True)

    def stop(self):
        self.running = False

    def _listen_loop(self):
        try:
            import sounddevice as sd
            import numpy as np
            import tempfile
            import wave

            SAMPLE_RATE = 16000
            BLOCK_SIZE = 1024
            SILENCE_THRESHOLD = 0.01
            MIN_SPEECH_SECONDS = 0.5
            SILENCE_AFTER_SPEECH = 1.2

            audio_buffer = []
            speaking = False
            silence_count = 0
            speech_count = 0

            def audio_callback(indata, frames, time_info, status):
                nonlocal speaking, silence_count, speech_count, audio_buffer
                volume = np.sqrt(np.mean(indata**2))

                if volume > SILENCE_THRESHOLD:
                    speaking = True
                    silence_count = 0
                    speech_count += 1
                    audio_buffer.append(indata.copy())
                elif speaking:
                    silence_count += 1
                    audio_buffer.append(indata.copy())

                    blocks_per_second = SAMPLE_RATE / BLOCK_SIZE
                    if silence_count > SILENCE_AFTER_SPEECH * blocks_per_second:
                        if speech_count > MIN_SPEECH_SECONDS * blocks_per_second:
                            # Save and transcribe
                            audio_data = np.concatenate(audio_buffer, axis=0)
                            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                                tmp_path = f.name
                            with wave.open(tmp_path, 'wb') as wf:
                                wf.setnchannels(1)
                                wf.setsampwidth(2)
                                wf.setframerate(SAMPLE_RATE)
                                wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
                            text = transcribe_audio(tmp_path)
                            os.unlink(tmp_path)
                            if text and len(text) > 2:
                                self.on_speech(text)

                        audio_buffer = []
                        speaking = False
                        silence_count = 0
                        speech_count = 0

            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype='float32',
                blocksize=BLOCK_SIZE,
                callback=audio_callback
            ):
                while self.running:
                    sd.sleep(100)

        except ImportError:
            print(json.dumps({"type": "thinking", "text": "Voice deps missing — run: pip3 install sounddevice faster-whisper"}), flush=True)
        except Exception as e:
            print(json.dumps({"type": "error", "text": f"Voice listener error: {e}"}), flush=True)
