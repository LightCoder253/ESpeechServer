
from flask import Flask, request, jsonify
import os
import subprocess
import tempfile
import speech_recognition as sr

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


@app.route('/uploadAudio', methods=['POST'])
def upload_audio():
    try:
        audio_data = request.get_data()

        if not audio_data:
            return jsonify({'error': 'No audio received'}), 400

        with tempfile.TemporaryDirectory() as temp_dir:
            input_file = os.path.join(temp_dir, 'recording.m4a')
            output_file = os.path.join(temp_dir, 'recording.wav')

            with open(input_file, 'wb') as f:
                f.write(audio_data)

            # Convert M4A to WAV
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


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
