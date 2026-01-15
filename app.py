import streamlit as st
from openai import OpenAI
import os
import speech_recognition as sr
from gtts import gTTS  # <--- NEW: Google Text-to-Speech
from dotenv import load_dotenv

# --- PAGE SETUP ---
st.set_page_config(page_title="Travel AI", page_icon="🌏", layout="centered")

# --- 1. SETUP ---
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    st.error("❌ API Key is missing!")
    st.stop()

client = OpenAI(api_key=api_key)

# --- CONFIGURATION ---
# Format: "Language Name": "Language Code"
LANGUAGE_CODES = {
    "English": "en",
    "Hindi": "hi",
    "Malayalam": "ml",
    "Tamil": "ta",
    "Telugu": "te",
    "Kannada": "kn",
    "Bengali": "bn",
    "Marathi": "mr",
    "Gujarati": "gu"
}

# --- 2. HELPER FUNCTIONS ---

def transcribe_with_google(audio_path, lang_code):
    """
    Listens using Google Speech Recognition.
    """
    recognizer = sr.Recognizer()
    try:
        # Convert simple code (ml) to Region code (ml-IN) for better recognition
        region_code = f"{lang_code}-IN" if lang_code != "en" else "en-US"
        
        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language=region_code)
            return text
    except sr.UnknownValueError:
        st.warning("🤷 Could not understand audio. Please speak clearly.")
        return None
    except Exception as e:
        st.error(f"❌ Error: {e}")
        return None

def get_ai_response(user_text, target_language, mode="voice"):
    # Find key from value
    lang_name = [k for k, v in LANGUAGE_CODES.items() if v == target_language][0]
    
    if mode == "voice":
        instructions = f"""
        You are a travel assistant.
        1. User speaks **{lang_name}**.
        2. Reply in **{lang_name}** (Native Script).
        3. Keep it SHORT (Max 2 sentences).
        """
    else:
        instructions = f"""
        You are a detailed Travel Guide.
        Reply in **{lang_name}**.
        """

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_text}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"❌ AI Brain Error: {e}")
        return None

def text_to_speech_native(text, lang_code):
    """
    Uses Google TTS for NATIVE pronunciation.
    OpenAI TTS sounds bad for Indian languages, Google is better here.
    """
    try:
        # gTTS generates the audio
        tts = gTTS(text=text, lang=lang_code, slow=False)
        filename = "response.mp3"
        tts.save(filename)
        return filename
    except Exception as e:
        st.error(f"❌ TTS Error: {e}")
        return None

# --- 3. MAIN UI ---

st.title("🌏 Multilingual AI Travel Assistant")
tab1, tab2 = st.tabs(["🎤 Speak Now", "💬 Chat Now"])

# ==========================
# TAB 1: SPEAK NOW (Voice)
# ==========================
with tab1:
    st.header("🗣️ Voice Mode")
    
    # Select Language (Default Malayalam)
    selected_lang_name = st.selectbox("Select your language:", list(LANGUAGE_CODES.keys()), index=2)
    selected_code = LANGUAGE_CODES[selected_lang_name]
    
    st.write("👇 **Click to Record:**")
    
    audio_value = st.audio_input("Record Voice Query")

    if audio_value:
        st.write(f"⏳ Listening...")
        
        # 1. Save File Locally
        temp_filename = "temp_input.wav"
        with open(temp_filename, "wb") as f:
            f.write(audio_value.getbuffer())
        
        # 2. Transcribe (Google Listen)
        user_text = transcribe_with_google(temp_filename, selected_code)
        
        if user_text:
            st.success(f"**You said:** {user_text}")
            
            # 3. AI Response (OpenAI Think)
            ai_text = get_ai_response(user_text, target_language=selected_code, mode="voice")
            
            if ai_text:
                st.markdown(f"**🤖 AI Replies:** {ai_text}")
                
                # 4. Speak (Google Speak - Native Voice)
                voice_file = text_to_speech_native(ai_text, selected_code)
                if voice_file:
                    st.audio(voice_file, format="audio/mp3", autoplay=True)

# ==========================
# TAB 2: CHAT NOW (Text)
# ==========================
with tab2:
    st.header("💬 Chat Mode")
    chat_lang_name = st.selectbox("Language for chat:", list(LANGUAGE_CODES.keys()), index=0, key="chat_lang_select")
    chat_code = LANGUAGE_CODES[chat_lang_name]

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask about places..."):
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = get_ai_response(prompt, target_language=chat_code, mode="chat")
                st.markdown(response)
        st.session_state.messages.append({"role": "assistant", "content": response})