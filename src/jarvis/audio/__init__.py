"""Lazy facade for the Jarvis voice layer."""


def speak(*args, **kwargs):
    from jarvis.audio.tts import speak as _speak

    return _speak(*args, **kwargs)


def transcribe_audio_file(*args, **kwargs):
    from jarvis.audio.stt import transcribe_audio_file as _transcribe_audio_file

    return _transcribe_audio_file(*args, **kwargs)


def transcribe_microphone_vosk(*args, **kwargs):
    from jarvis.audio.stt import transcribe_microphone_vosk as _transcribe_microphone_vosk

    return _transcribe_microphone_vosk(*args, **kwargs)


def listen_for_wake_word(*args, **kwargs):
    from jarvis.audio.wakeword import listen_for_wake_word as _listen_for_wake_word

    return _listen_for_wake_word(*args, **kwargs)


def start_wake_word_detection(*args, **kwargs):
    from jarvis.audio.integration import start_wake_word_detection as _start_wake_word_detection

    return _start_wake_word_detection(*args, **kwargs)


def stop_wake_word_detection(*args, **kwargs):
    from jarvis.audio.integration import stop_wake_word_detection as _stop_wake_word_detection

    return _stop_wake_word_detection(*args, **kwargs)


__all__ = [
    "listen_for_wake_word",
    "speak",
    "start_wake_word_detection",
    "stop_wake_word_detection",
    "transcribe_audio_file",
    "transcribe_microphone_vosk",
]
