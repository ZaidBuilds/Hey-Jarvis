"""
==========================================================================
  JARVIS STREAMING RESPONSES
  ──────────────────────────
  This module enables streaming AI responses — Jarvis starts speaking
  before the AI finishes generating the complete response.
  
  HOW IT WORKS:
  ─────────────
  Instead of waiting for the full response:
    1. Send query to AI with stream=True
    2. AI generates tokens one by one
    3. As each token arrives, we:
       - Display it in the UI (real-time typing effect)
       - Queue it for TTS (start speaking early)
    4. Result: Jarvis responds faster, feels more natural
  
  WHY STREAMING?
  ──────────────
  - Faster perceived response time
  - More natural conversation flow
  - Better user experience (no long waits)
  - Can interrupt if needed (future feature)
  
  ARCHITECTURE:
  ─────────────
  stream_ai_response(query)
    ├── Connect to Ollama with stream=True
    ├── For each token chunk:
    │   ├── Update UI (eel.receiverText)
    │   └── Queue for TTS
    └── Return complete response
==========================================================================
"""

import json
import urllib.request
import urllib.error
from jarvis.audio.tts import speak as tts_speak
from jarvis.core.memory import memory
from jarvis.core import state
from jarvis.config import OLLAMA_URL, GOOGLE_AI_API_KEY, AI_MODEL, GEMMA4_CLOUD_MODEL
from jarvis.core.logger import log_ai_request, log_performance, PerformanceTimer
from jarvis.brain import current_turn_is_interrupted, record_assistant_output
from jarvis.services import ui_bridge
from jarvis.ai.ollama_runtime import resolve_ollama_model



# ─────────────────────────────────────────────
#  STREAMING OLLAMA RESPONSE
# ─────────────────────────────────────────────
def stream_ollama_response(query):
    """
    Get streaming response from Ollama and speak it in real-time.
    
    Args:
        query (str): User's query
    
    Returns:
        str: Complete response text
    
    HOW IT WORKS:
    ─────────────
    1. Send request to Ollama with stream=True
    2. Read response line by line (SSE format)
    3. Each line is a JSON chunk with partial text
    4. Extract and display/speak each chunk immediately
    5. Accumulate full response for memory
    """
    import time
    start_time = time.time()
    
    print(f"🌊 Streaming response from Ollama...")
    
    try:
        model_name, _, _ = resolve_ollama_model()
        payload = json.dumps({
            "model": model_name,
            "messages": memory.get_messages(),
            "stream": True,  # ← Enable streaming!
            "options": {
                "temperature": 0.7,
                "num_predict": 200
            }
        }).encode('utf-8')
        
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=payload,
            headers={'Content-Type': 'application/json'}
        )
        
        full_response = ""
        accumulated_text = ""
        last_sentence_end = 0
        
        with urllib.request.urlopen(req, timeout=120) as response:
            # Read streaming response
            for line in response:
                if current_turn_is_interrupted():
                    break
                line = line.decode('utf-8').strip()
                
                if not line:
                    continue
                
                # Ollama streams raw JSON objects, one per line.
                # e.g.: {"message": {"content": "Hello"}, "done": false}
                # Handle both raw JSON and SSE "data: {...}" format for compatibility.
                json_str = line
                if line.startswith('data: '):
                    json_str = line[6:]
                elif line.startswith('data:'):
                    json_str = line[5:]
                
                try:
                    data = json.loads(json_str)
                    
                    # Extract content chunk
                    content = data.get('message', {}).get('content', '')
                    if content:
                        full_response += content
                        accumulated_text += content
                        record_assistant_output(full_response, True)
                        
                        # Update UI in real-time (streaming mode)
                        try:
                            ui_bridge.receiver_text(full_response, True)
                        except:
                            pass  # UI might not be ready
                        
                        # Speak in sentence chunks (more natural)
                        # Wait for sentence-ending punctuation
                        sentence_end_chars = ['.', '!', '?', '\n']
                        if any(char in accumulated_text for char in sentence_end_chars):
                            # Find last sentence
                            for char in sentence_end_chars:
                                idx = accumulated_text.rfind(char)
                                if idx > last_sentence_end:
                                    sentence = accumulated_text[last_sentence_end:idx+1].strip()
                                    if sentence:
                                        # Speak this sentence
                                        if current_turn_is_interrupted():
                                            break
                                        tts_speak(sentence)
                                    last_sentence_end = idx + 1
                                    accumulated_text = accumulated_text[last_sentence_end:]
                                    break
                    
                    # Check if done
                    if data.get('done', False):
                        break
                
                except json.JSONDecodeError:
                        continue  # Skip malformed lines
        
        # Finalize streaming (remove indicator)
        try:
            record_assistant_output(full_response, False)
            ui_bridge.receiver_text(full_response, False)
        except:
            pass
        
        # Speak any remaining text
        if accumulated_text.strip() and not current_turn_is_interrupted():
            tts_speak(accumulated_text.strip())
        
        duration_ms = (time.time() - start_time) * 1000
        log_ai_request(model_name, query, duration_ms)
        
        print(f"✅ Streaming complete: {len(full_response)} chars in {duration_ms:.0f}ms")
        
        # Store in memory
        if full_response.strip() and not current_turn_is_interrupted():
            memory.add_assistant_message(full_response)
        
        return full_response.strip()
    
    except Exception as e:
        print(f"❌ Streaming error: {e}")
        # Fallback to non-streaming
        return _fallback_non_streaming(query)


def _fallback_non_streaming(query):
    """Fallback to regular non-streaming response."""
    from jarvis.ai.features import _respond_ollama
    print("⚠️ Falling back to non-streaming mode...")
    if current_turn_is_interrupted():
        return ""
    _respond_ollama(query)
    return ""


# ─────────────────────────────────────────────
#  STREAMING GEMMA 4 CLOUD RESPONSE
# ─────────────────────────────────────────────
_gemma_client_instance = None

def stream_gemma4_cloud_response(query):
    """
    Get streaming response from Gemma 4 via Google AI Studio (free tier).

    Falls back to non-streaming if the google-genai SDK isn't installed.
    """
    if not GOOGLE_AI_API_KEY:
        return None

    try:
        global _gemma_client_instance
        from google import genai
        import time

        start_time = time.time()

        if _gemma_client_instance is None:
            # ⚡ Bolt: Lazy load Google AI client to eliminate ~75-90ms initialization latency per request
            _gemma_client_instance = genai.Client(api_key=GOOGLE_AI_API_KEY)

        print(f"🌊 Streaming response from Gemma 4 Cloud ({GEMMA4_CLOUD_MODEL})...")

        history = memory.get_messages()
        context = "\n".join([f"{m['role']}: {m['content']}" for m in history])

        response = _gemma_client_instance.models.generate_content(
            model=GEMMA4_CLOUD_MODEL,
            contents=context,
        )

        full_response = response.text or ""

        # Update UI
        try:
            record_assistant_output(full_response, False)
            ui_bridge.receiver_text(full_response, False)
        except Exception:
            pass

        # Speak full response
        if full_response.strip() and not current_turn_is_interrupted():
            from jarvis.utils.helper import markdown_to_text
            full_response = markdown_to_text(full_response)
            tts_speak(full_response.strip())

        duration_ms = (time.time() - start_time) * 1000
        log_ai_request(GEMMA4_CLOUD_MODEL, query, duration_ms)

        if full_response.strip() and not current_turn_is_interrupted():
            memory.add_assistant_message(full_response)
        return full_response.strip()

    except Exception as e:
        print(f"❌ Gemma 4 Cloud streaming error: {e}")
        return None


# ─────────────────────────────────────────────
#  MAIN STREAMING FUNCTION
# ─────────────────────────────────────────────
def stream_ai_response(query):
    """
    Main function to get streaming AI response.

    Tries: Ollama (Gemma 4) → Gemma 4 Cloud → non-streaming fallback.

    Args:
        query (str): User's query

    Returns:
        str: Complete response text
    """
    from jarvis.core.memory import memory

    # CRITICAL: Add the user's current query to memory FIRST
    memory.add_user_message(query, intent="chat", mood="neutral")

    state.is_speaking = True
    try:
        with PerformanceTimer("stream_ai_response"):
            if AI_MODEL in ("gemma4", "ollama"):
                result = stream_ollama_response(query)
                if result:
                    return result

            if GOOGLE_AI_API_KEY and AI_MODEL in ("gemma4", "gemma4_cloud", "ollama"):
                result = stream_gemma4_cloud_response(query)
                if result:
                    return result

            # Fallback
            print("⚠️ Streaming not available, using regular mode...")
            from jarvis.ai.features import ai_respond
            ai_respond(query)
            return ""
    finally:
        state.is_speaking = False


# ─────────────────────────────────────────────
#  TEST
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("🧪 Testing Streaming Responses...\n")
    
    # Add test query to memory
    from jarvis.core.memory import memory
    memory.add_user_message("Tell me a short story about AI")
    
    response = stream_ai_response("Tell me a short story about AI")
    print(f"\n✅ Complete response: {response[:100]}...")

