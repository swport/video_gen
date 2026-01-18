SCRIPT_DIR="$( cd "$(dirname "${BASH_SOURCE[0]}")" && pwd )"
set -a
source "$SCRIPT_DIR/properties/religious_hin.properties"
set +a

echo "Started at: $(date)"
START_TIME=$(date +%s)

rm -f outputs/*.mp4 outputs/*.json outputs/*.txt outputs/*.wav

python kokoro/kokoro_tts.py --outdir "outputs" --voice "kokoro/voices/nicole_mix_1.pt" --text-file "$script" --lang-code a

DUR=$(ffprobe -v error -show_entries format=duration \
-of default=noprint_wrappers=1:nokey=1 outputs/output.wav)
DUR=${DUR%.*}
# DUR=36

if [[ "$bg_video" == */RANDOM ]]; then
    video_dir="${bg_video%/RANDOM}"
    
    get_video_duration() {
        ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$1"
    }
    
    declare -a selected_videos
    total_duration=0
    
    while (( total_duration < DUR )); do
        random_video=$(find "$video_dir" -type f \( -iname "*.mp4" -o -iname "*.mov" -o -iname "*.avi" \) | shuf -n 1)
        video_duration=$(get_video_duration "$random_video")
        video_duration=${video_duration%.*}
        
        selected_videos+=("$random_video")
        total_duration=$((total_duration + video_duration))
        
        echo "Selected video: $random_video (duration: ${video_duration}s, total: ${total_duration}s)"
    done
    
    if [ ${#selected_videos[@]} -eq 1 ]; then
        bg_video="${selected_videos[0]}"
        echo "Using single video: $bg_video"
    else
        concat_file="outputs/concat_list.txt"
        > "$concat_file"
        for video in "${selected_videos[@]}"; do
            abs_video="$(cd "$(dirname "$video")" && pwd -W 2>/dev/null || pwd)/$(basename "$video")"
            abs_video="${abs_video//\\/\\\\}"
            echo "file '$abs_video'" >> "$concat_file"
        done
        
        ffmpeg -f concat -safe 0 -i "$concat_file" -c copy "outputs/concat_video.mp4"
        bg_video="outputs/concat_video.mp4"
        echo "Concatenated ${#selected_videos[@]} videos into: $bg_video"
    fi
fi

if [[ "$bg_audio" == */RANDOM ]]; then
    audio_dir="${bg_audio%/RANDOM}"
    bg_audio=$(find "$audio_dir" -type f \( -iname "*.wav" -o -iname "*.mp3" -o -iname "*.m4a" \) | shuf -n 1)
    echo "Selected random audio: $bg_audio"
fi

echo "Using background video: $bg_video"
echo "Using background audio: $bg_audio"

ffmpeg -y \
-stream_loop -1 -i "$bg_video" \
-i outputs/output.wav \
-vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(in_w-1080)/2:(in_h-1920)/2" \
-map 0:v -map 1:a \
-t $DUR \
-c:v libx264 -pix_fmt yuv420p \
-c:a aac \
-shortest outputs/output_1draft.mp4

ffmpeg -i outputs/output_1draft.mp4 -i assets/black-overlay.png \
-filter_complex "[1:v]scale=1100:1940[scaled];[0:v][scaled]overlay=-10:-10" \
outputs/output_2draft.mp4

python whisper/burn_caption.py -i "outputs/output_2draft.mp4" -o "outputs/output_3draft.mp4"

ffmpeg -i outputs/output_3draft.mp4 -stream_loop -1 -i "$bg_audio" \
-filter_complex "[0:v]setpts=PTS/1.10[v]; \
[1:a]volume=${bg_audio_volume}*0.3[bg]; \
[0:a][bg]amix=inputs=2:duration=first,atempo=1.10[a]" \
-map "[v]" -map "[a]" \
-t $DUR \
-c:v libx264 -preset fast -pix_fmt yuv420p \
-c:a aac -movflags +faststart \
"$output"

END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
echo "Finished at: $(date)"
echo "Total time: ${DURATION}s ($(printf '%02d:%02d:%02d' $((DURATION / 3600)) $((DURATION % 3600 / 60)) $((DURATION % 60))))"