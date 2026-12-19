
from flask import Flask, request, jsonify, send_file
import os
import subprocess
import tempfile
import speech_recognition as sr
import edge_tts
import asyncio
from io import BytesIO

app = Flask(__name__)


@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'status': 'online',
        'message': 'ESpeechServer is running!'
    }), 200


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200


# ==========================================
# SPEECH TO TEXT
# ==========================================

@app.route('/uploadAudio', methods=['POST'])
def upload_audio():

    try:
        audio_data = request.get_data()

        if not audio_data:
            return jsonify({
                'error': 'No audio received'
            }), 400

        with tempfile.TemporaryDirectory() as temp_dir:

            input_file = os.path.join(temp_dir, 'recording')
            output_file = os.path.join(temp_dir, 'recording.wav')

            if audio_data[:4] == b'RIFF':
                with open(output_file, 'wb') as f:
                    f.write(audio_data)

            else:
                input_file += '.m4a'

                with open(input_file, 'wb') as f:
                    f.write(audio_data)

                result = subprocess.run(
                    [
                        'ffmpeg', '-y',
                        '-i', input_file,
                        '-ac', '1',
                        '-ar', '16000',
                        '-sample_fmt', 's16',
                        output_file
                    ],
                    capture_output=True,
                    text=True
                )

                if result.returncode != 0:
                    return jsonify({
                        'error': 'Audio conversion failed',
                        'details': result.stderr[-1500:]
                    }), 500

            transcription = speech_to_text(output_file)

            return jsonify({
                'transcription': transcription
            }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


def speech_to_text(file_name):

    recognizer = sr.Recognizer()

    with sr.AudioFile(file_name) as source:
        audio = recognizer.record(source)

    try:
        return recognizer.recognize_google(audio)

    except sr.UnknownValueError:
        return "Could not understand audio"

    except sr.RequestError as e:
        return f"Speech recognition error: {e}"


# ==========================================
# TEXT TO SPEECH - EDGE TTS
# ==========================================

@app.route('/speak', methods=['POST'])
def speak():

    try:
        data = request.get_json(silent=True) or {}
        text = data.get('text', '').strip()

        if not text:
            return jsonify({
                'error': 'No text received'
            }), 400

        async def generate_audio():

            communicate = edge_tts.Communicate(
                text,
                voice="en-US-AriaNeural"
            )

            audio_buffer = BytesIO()

            async for chunk in communicate.stream():

                if chunk["type"] == "audio":
                    audio_buffer.write(chunk["data"])

            audio_buffer.seek(0)

            return audio_buffer

        audio_buffer = asyncio.run(generate_audio())

        if audio_buffer.getbuffer().nbytes == 0:
            return jsonify({
                'error': 'No audio was generated'
            }), 500

        return send_file(
            audio_buffer,
            mimetype='audio/mpeg',
            as_attachment=False,
            download_name='speech.mp3'
        )

    except Exception as e:
        return jsonify({
            'error': str(e)
        }), 500


if __name__ == '__main__':

    port = int(os.environ.get('PORT', 10000))

    app.run(
        host='0.0.0.0',
        port=port
    )
