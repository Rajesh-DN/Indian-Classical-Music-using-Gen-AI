pip install google-genai yt-dlp python-vlc

import os
# import vlc
import yt_dlp

from google import genai
from google.genai import types

os.environ["GEMINI_API_KEY"] = ""

# Ensure your GEMINI_API_KEY environment variable is set

# export GEMINI_API_KEY=""
client = genai.Client()

# Global variable to track the current media player instance
current_player = None

# 2. Define Tools for the Agent

def search_and_play_rag(raaga_name: str) -> str:
    """Searches YouTube for a specific Indian classical raaga or track, downloads/streams it, and plays it.

    Args:
        raaga_name: The name of the raaga, artist, or song to play (e.g.,
          "Raaga Bhairavi sitar", "Pandit Bhimsen Joshi").
    """
    global current_player

    # Stop any music currently playing
    if current_player:
        current_player.stop()

    search_query = f"ytsearch1:{raaga_name} Indian classical music"

    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_query, download=False)
            if "entries" in info and len(info["entries"]) > 0:
                video = info["entries"][0]
                audio_url = video["url"]
                title = video["title"]

                # Play the audio stream using VLC
                current_player = vlc.MediaPlayer(audio_url)
                current_player.play()

                return f"Now playing: '{title}'. Use the 'stop' command to halt playback."
            else:
                return "Could not find any matching audio tracks."
    except Exception as e:
        return f"Error trying to play music: {str(e)}"

def download_raaga(raaga_name: str) -> str:
    """Downloads the audio file of an Indian classical track to the local machine.

    Args:
        raaga_name: The description or name of the music to download.
    """
    search_query = f"ytsearch1:{raaga_name} Indian classical music"

    # Saves file as an MP3 in the current directory
    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "outtmpl": "%(title)s.%(ext)s",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(search_query, download=True)
            title = info["entries"][0]["title"] if "entries" in info else info["title"]
            return f"Successfully downloaded: {title}.mp3 to your project folder."
    except Exception as e:
        return f"Download failed. Ensure ffmpeg is installed on your system. Error: {str(e)}"

def stop_music() -> str:
    """Stops the currently playing music track."""
    global current_player
    if current_player:
        current_player.stop()
        return "Music playback stopped."
    return "No music is currently playing."


# Map string names to the actual python functions for execution

# def search_and_play_rag ():
#    print('Searching and Playing Raga')
# def download_raaga ():
#    print('Downloding Raga')
# def stop_music ():
#    print('Stopping Music')

tools_map = {
   "search_and_play_rag": search_and_play_rag,
   "download_raaga": download_raaga,
   "stop_music": stop_music,
}

# 3. Agent Execution Configuration
system_instruction = (
    "You are an expert AI assistant specializing in Indian Classical Music (Hindustani and Carnatic). "
    "You answer conceptual questions about raagas, taalas, gharanas, and legends. "
    "If the user wants to listen to a specific raaga, artist, or instrument, call the `search_and_play_rag` tool. "
    "If the user explicitly asks to download a track, call the `download_raaga` tool. "
    "If they ask to turn it off, quiet, or stop, call `stop_music`."
)

config = types.GenerateContentConfig(
    system_instruction=system_instruction,
    tools=[search_and_play_rag, download_raaga, stop_music],
    temperature=0.3,
)

# 4. Interactive Agent Loop
print("🎵 Indian Classical Music AI Agent Initialized! 🎵")
print("Ask questions, request to play songs, or download tracks. Type 'exit' to quit.\n")

# Maintain a chat session to remember context
chat = client.chats.create(model="gemini-2.5-flash", config = types.GenerateContentConfig(
    system_instruction=system_instruction,
    tools=[search_and_play_rag, download_raaga, stop_music],
    temperature=0.3,
))

while True:
    user_input = input("\nYou: ")
    if user_input.lower() == "exit":
        if current_player:
            current_player.stop()
        break

    # Send message to the model
    response = chat.send_message(user_input, config=config)

    # Handle Function Calls if the model decided to use a tool
    if response.function_calls:
        for function_call in response.function_calls:
            name = function_call.name
            args = function_call.args

            print(f"\n[Agent Action] Executing tool: {name}...")
            # Execute the function using our tool mapping
            tool_result = tools_map[name](**args)
            print(f"[Agent System]: {tool_result}")

            # Send the tool output back to the model so it can finalize its verbal response
            final_response = chat.send_message(
                types.Part.from_function_response(
                    name=name, response={"result": tool_result}
                )
            )
            print(f"\nAI: {final_response.text}")
    else:
        # If no tool was needed, just print the educational response
        print(f"\nAI: {response.text}")



