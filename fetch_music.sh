SCRIPT_DIR="$( cd "$(dirname "${BASH_SOURCE[0]}")" && pwd )"
YOUTUBE_URL="https://www.youtube.com/playlist?list=PLsb1ddYEo_FuGyOZZWWXasWg0EvhrhiUk"
OUTPUT_FOLDER="${1:-bg_audio}"
FILE_NAME="${2:-bg_music_soft_piano_3.wav}"
MAX_LENGTH="${3:-30}"
TEMP_FOLDER="$OUTPUT_FOLDER/temp"
COOKIES_FILE="$SCRIPT_DIR/ytdl_cookies.txt"

mkdir -p "$OUTPUT_FOLDER"
mkdir -p "$TEMP_FOLDER"

yt-dlp -x --audio-format wav \
--cookies "$COOKIES_FILE" \
--max-downloads 30 \
--match-filter "duration < 300" \
-P "$TEMP_FOLDER" \
-o "%(playlist_index)s_%(id)s.%(ext)s" \
"$YOUTUBE_URL"

counter=1
for audio_file in "$TEMP_FOLDER"/*.wav; do
    if [ -f "$audio_file" ]; then
        num_files=$(ls -1 "$TEMP_FOLDER"/*.wav 2>/dev/null | wc -l)
        
        if [ "$num_files" -eq 1 ]; then
            output_name="$FILE_NAME"
        else
            base_name="${FILE_NAME%.*}"
            ext="${FILE_NAME##*.}"
            output_name="${base_name}_${counter}.${ext}"
        fi
        
        ffmpeg -i "$audio_file" -t "$MAX_LENGTH" -c:a pcm_s16le "$OUTPUT_FOLDER/$output_name" -y
        
        counter=$((counter + 1))
    fi
done

rm -rf "$TEMP_FOLDER"