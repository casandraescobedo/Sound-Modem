# Sound Modem - send text over sound (Physical Layer project)

# How it works:
  # text -> bytes -> bits -> tones (low tone = 0, high tone = 1) -> speaker
  # microphone -> find the tones -> bits -> bytes -> text

# Message layout (what we send):
  # [start marker tone] [length byte] [text bytes] [checksum byte]

# Usage:
  #python modem.py send "hello"          play a message out of the speaker
  #python modem.py listen                record from the mic and decode
  #python modem.py save msg.wav "hello"  write a message to a sound file
  #python modem.py decode msg.wav        decode a message from a sound file

import sys
import wave
import numpy as np

SAMPLE_RATE = 44100
BIT_TIME = 0.1 # seconds per bit (10 bits/sec; slow but reliable)
FREQ_0 = 1000  # Hz tone that means bit 0
FREQ_1 = 2000  # Hz tone that means bit 1
FREQ_START = 3000 # Hz tone used as the "message is starting" marker
MARKER_TIME = 0.3 # seconds the start marker lasts
SAMPLES_PER_BIT = int(SAMPLE_RATE * BIT_TIME)


#SENDING 

def make_tone(freq, seconds):
    """Make a sine wave of one frequency."""
    t = np.arange(int(SAMPLE_RATE * seconds)) / SAMPLE_RATE
    return 0.8 * np.sin(2 * np.pi * freq * t)


def checksum(data):
    """Add up all the bytes (wrapping at 256). Receiver does the same to check."""
    return sum(data) % 256


def bytes_to_bits(data):
    bits = []
    for byte in data:
        for i in range(7, -1, -1): # MSB first
            bits.append((byte >> i) & 1)
    return bits


def encode(text):
    """Turn text into an array of audio samples."""
    payload = text.encode("utf-8")
    if len(payload) > 255:
        raise ValueError("Message too long (max 255 bytes)")
    frame = bytes([len(payload)]) + payload + bytes([checksum(payload)])

    audio = [np.zeros(int(SAMPLE_RATE * 0.3)),# short silence
             make_tone(FREQ_START, MARKER_TIME)] # start marker
    for bit in bytes_to_bits(frame):
        audio.append(make_tone(FREQ_1 if bit else FREQ_0, BIT_TIME))
    audio.append(np.zeros(int(SAMPLE_RATE * 0.3)))# short silence
    return np.concatenate(audio)


#RECEIVING 

def tone_strength(chunk, freq):
    """How much of a given frequency is in this chunk of audio?"""
    spectrum = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
    bin_index = int(round(freq * len(chunk) / SAMPLE_RATE))
    return spectrum[bin_index - 1:bin_index + 2].max()


def find_marker_end(audio):
    """Scan the audio for the start marker; return where it ends (or None)."""
    window = int(SAMPLE_RATE * 0.02)
    hop = window // 2
    needed = int(MARKER_TIME / 0.02) - 3 #how many windows in a row = marker
    run = 0
    for start in range(0, len(audio) - window, hop):
        chunk = audio[start:start + window]
        s = tone_strength(chunk, FREQ_START)
        others = max(tone_strength(chunk, FREQ_0), tone_strength(chunk, FREQ_1))
        if s > 3 * others and s > 5: #marker tone clearly the loudest
            run += 1
        else:
            if run >= needed:
                return start #marker just ended
            run = 0
    return None


def read_byte(audio, pos):
    """Decode 8 bits starting at sample position pos. Returns (byte, next_pos)."""
    value = 0
    for _ in range(8):
        #only look at the middle half of the bit so timing errors don't matter
        a = pos + SAMPLES_PER_BIT // 4
        b = pos + 3 * SAMPLES_PER_BIT // 4
        chunk = audio[a:b]
        bit = 1 if tone_strength(chunk, FREQ_1) > tone_strength(chunk, FREQ_0) else 0
        value = (value << 1) | bit
        pos += SAMPLES_PER_BIT
    return value, pos


def decode(audio):
    """Turn audio samples back into text. Returns (text, status)."""
    pos = find_marker_end(audio)
    if pos is None:
        return None, "No start marker found"
    if pos + SAMPLES_PER_BIT * 16 > len(audio):
        return None, "Audio ended too early"

    length, pos = read_byte(audio, pos)
    if pos + SAMPLES_PER_BIT * 8 * (length + 1) > len(audio):
        return None, "Audio ended too early (bad length byte?)"
    payload = []
    for _ in range(length):
        byte, pos = read_byte(audio, pos)
        payload.append(byte)
    received_sum, pos = read_byte(audio, pos)

    if received_sum != checksum(payload):
        return None, "Checksum FAILED - message was corrupted"
    return bytes(payload).decode("utf-8", errors="replace"), "OK (checksum matches)"


# Files and live audio 

def save_wav(filename, audio):
    data = (audio * 32767).astype(np.int16)
    with wave.open(filename, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(data.tobytes())


def load_wav(filename):
    with wave.open(filename, "rb") as f:
        raw = f.readframes(f.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32767


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]

    if cmd == "save":
        save_wav(sys.argv[2], encode(sys.argv[3]))
        print("Saved", sys.argv[2])
    elif cmd == "decode":
        text, status = decode(load_wav(sys.argv[2]))
        print("Status:", status)
        print("Message:", text)
    elif cmd == "send":
        import sounddevice as sd #only needed for live audio
        print("Playing message...")
        sd.play(encode(sys.argv[2]), SAMPLE_RATE)
        sd.wait()
        print("Done.")
    elif cmd == "listen":
        import sounddevice as sd
        seconds = int(sys.argv[2]) if len(sys.argv) > 2 else 15
        print(f"Listening for {seconds} seconds... start the sender now.")
        rec = sd.rec(seconds * SAMPLE_RATE, samplerate=SAMPLE_RATE, channels=1)
        sd.wait()
        text, status = decode(rec[:, 0].astype(np.float64))
        print("Status:", status)
        print("Message:", text)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
