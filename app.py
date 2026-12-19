
from flask import Flask, request, jsonify
import os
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

        file_name = 'recording.wav'

        with open(file_name, 'wb') as f:
            f.write(audio_data)

        transcription = speech_to_text(file_name)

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
