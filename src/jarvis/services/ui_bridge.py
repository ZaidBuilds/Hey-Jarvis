"""
Frontend bridge helpers.

Core runtime modules should depend on these helpers instead of reaching into the
frontend transport directly.
"""

from jarvis.utils.eel_compat import eel


def display_message(text):
    if hasattr(eel, 'DisplayMessage'):
        eel.DisplayMessage(text)


def receiver_text(text, is_streaming=False):
    if hasattr(eel, 'receiverText'):
        eel.receiverText(text, is_streaming)


def sender_text(text, is_streaming=False):
    if hasattr(eel, 'senderText'):
        eel.senderText(text, is_streaming)


def show_idle():
    if hasattr(eel, 'ShowHood'):
        eel.ShowHood()


def response_complete():
    eel.responseComplete()


def trigger_mic():
    eel.triggerMicClick()


def toggle_continuous_mode(enabled):
    eel.toggleContinuousMode(bool(enabled))


def play_assistant_sound():
    eel.playAssistantSound()
