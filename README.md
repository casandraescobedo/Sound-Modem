# Sound-Modem
It is a small Python program that sends a text message using sound. The sender turns the
message into bits and plays each bit as a beep: a low beep (1000 Hz) for 0 and a
high beep (2000 Hz) for 1. The receiver listens with a microphone, decides which
beep it heard for each bit, and turns the bits back into text. A checksum at the
end of the message lets the receiver tell if the message got damaged

## How a message works

Text -> bytes + checksum -> bits -> beeps -> speaker -> (sound in the air)
-> microphone -> beeps -> bits -> bytes + checksum -> text

Every message is sent in this order: one second of silence, a start beep
(3000 Hz), the length of the message, the letters, and then the checksum

## What you need

- Python 3
- A computer with a speaker and a microphone
- The libraries in requirements.txt (numpy and sounddevice)

## Setup (Mac)

Open Terminal, go to the project folder, and run these one at a time:

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt

The first time you listen, macOS will ask for permission to use the microphone.
Click Allow

## How to run it

    python modem.py save msg.wav "hello"     (save a message as a sound file)
    python modem.py decode msg.wav           (read a message from a sound file)
    python modem.py send "hello"             (play a message out of the speaker)
    python modem.py listen                   (listen for 15 seconds)
    python modem.py listen 40                (listen for 40 seconds)

The first two commands do not need a speaker or a microphone, so they are a good
way to check that everything is installed

## Testing with real sound (one computer)

1. Open two Terminal windows. In each one, go to the project folder and run
   `source venv/bin/activate`
2. In window 2, type `python modem.py send "Hello networks class"` but do not
   press Enter yet
3. In window 1, run `python modem.py listen 40`
4. When window 1 says it is listening, press Enter in window 2
5. After about 40 seconds, window 1 should print `Status: OK (checksum matches)`
   and the message

## Tips

- Use a quiet room and keep the speaker close to the microphone.
- Keep the volume at about 50%
- If it says "No start marker found", try again. The microphone did not hear the
  start beep clearly
- If it says "Checksum FAILED", the message got damaged, which is what the
  checksum is for. Try again

## Limits

- It only works one way. There is no reply
- It can detect a damaged message, but it can't fix it. The sender has to send it
  again
- It is slow, about 10 bits per second, so a short sentence takes around 20
  seconds

## Made with

Python, NumPy, and sounddevice
