SCRIPT_DIR="$( cd "$(dirname "${BASH_SOURCE[0]}")" && pwd )"
YOUTUBE_URL="https://www.youtube.com/playlist?list=PL7d2vOLozm5kCzEGAZ181_vEKL2tDv_Wz"
OUTPUT_FOLDER="${1:-bg_videos}"
FILE_NAME="${2:-bg_video_1.mp4}"
MAX_LENGTH="${3:-30}"
TEMP_FOLDER="$OUTPUT_FOLDER/temp"
COOKIES_FILE="$SCRIPT_DIR/ytdl_cookies.txt"

mkdir -p "$OUTPUT_FOLDER"
mkdir -p "$TEMP_FOLDER"

yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" \
--merge-output-format mp4 \
--cookies "$COOKIES_FILE" \
--max-downloads 30 \
--match-filter "duration < 300" \
-P "$TEMP_FOLDER" \
-o "%(playlist_index)s_%(id)s.%(ext)s" \
"$YOUTUBE_URL"

counter=1
for video_file in "$TEMP_FOLDER"/*.mp4; do
    if [ -f "$video_file" ]; then
        num_files=$(ls -1 "$TEMP_FOLDER"/*.mp4 2>/dev/null | wc -l)
        
        if [ "$num_files" -eq 1 ]; then
            output_name="$FILE_NAME"
        else
            base_name="${FILE_NAME%.*}"
            ext="${FILE_NAME##*.}"
            output_name="${base_name}_${counter}.${ext}"
        fi
        
        ffmpeg -i "$video_file" -t "$MAX_LENGTH" -c:v libx264 -c:a aac -preset fast "$OUTPUT_FOLDER/$output_name" -y
        
        counter=$((counter + 1))
    fi
done

rm -rf "$TEMP_FOLDER"
