import argparse
import os
from pycaps import (
    TemplateLoader, SubtitleLayoutOptions, VerticalAlignment,
    VerticalAlignmentType, FadeIn, EventType, ElementType
)

class CaptionBurner:
    """Burn captions/subtitles onto videos using pycaps templates"""
    
    def __init__(
        self,
        input_video: str,
        output_video: str = None,
        template: str = "minimalist",
        font_size: int = 32,
        font_family: str = "Georgia, Cambria, Gadget, sans-serif",
        vertical_align: str = "center",
        vertical_offset: float = 0.25,
        enable_animation: bool = True
    ):
        self.input_video = input_video
        self.output_video = output_video
        self.template = template
        self.font_size = font_size
        self.font_family = font_family
        self.vertical_align = vertical_align
        self.vertical_offset = vertical_offset
        self.enable_animation = enable_animation
        
    def burn_captions(self):
        """Process video and burn captions"""
        print(f"Loading video: {self.input_video}")
        print(f"Using template: {self.template}")
        
        # Load template and configure it
        builder = TemplateLoader(self.template).with_input_video(self.input_video).load(False)
        
        # Configure layout options
        print(f"Configuring layout (align: {self.vertical_align}, offset: {self.vertical_offset})")
        
        # Map string alignment to enum
        align_type = VerticalAlignmentType.CENTER
        if self.vertical_align.lower() == "top":
            align_type = VerticalAlignmentType.TOP
        elif self.vertical_align.lower() == "bottom":
            align_type = VerticalAlignmentType.BOTTOM
        
        layout_options = SubtitleLayoutOptions(
            vertical_align=VerticalAlignment(
                align=align_type,
                offset=self.vertical_offset
            )
        )

        if self.output_video is not None:
            builder.with_output_video(output_video_path=self.output_video)
        
        builder.with_layout_options(layout_options)
        
        # Add custom CSS styling
        print(f"Applying custom styles (font: {self.font_family}, size: {self.font_size}px)")
        builder.add_css_content(f"""
    .word {{
      font-size: {self.font_size}px;
      font-weight: bold;
      font-family: '{self.font_family}';
      text-shadow: 2px 2px 5px gray;
    }}
""")
        
        # Add animation if enabled
        if self.enable_animation:
            print("Adding fade-in animation")
            builder.add_animation(
                animation=FadeIn(),
                when=EventType.ON_NARRATION_STARTS,
                what=ElementType.SEGMENT
            )
        
        # Build and run the pipeline
        print("Building pipeline...")
        pipeline = builder.build()
        
        print("Processing video with captions...")
        pipeline.run()
        
        print("✓ Captions burned successfully!")


def main():
    """Parse command line arguments and burn captions"""
    parser = argparse.ArgumentParser(
        description='Burn captions/subtitles onto videos using pycaps',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with default template
  python burn_caption.py -i input.mp4
  
  # Custom font size and position
  python burn_caption.py -i video.mp4 --font-size 48 --vertical-align bottom --vertical-offset 0.1
  
  # Different template without animation
  python burn_caption.py -i video.mp4 --template elegant --no-animation
  
  # Full customization
  python burn_caption.py -i input.mp4 -o output.mp4 --font-size 40 --font-family "Arial, sans-serif"
        """
    )
    
    # Required arguments
    parser.add_argument('-i', '--input', required=True,
                        help='Path to input video file')
    
    # Optional arguments
    parser.add_argument('-o', '--output', default=None,
                        help='Path to output video file (optional, pycaps will generate name)')
    parser.add_argument('--template', default='minimalist',
                        help='Template name to use (default: minimalist)')
    parser.add_argument('--font-size', type=int, default=32,
                        help='Font size in pixels (default: 32)')
    parser.add_argument('--font-family', default='Georgia, Cambria, Gadget, sans-serif',
                        help='Font family (default: Georgia, Cambria, Gadget, sans-serif)')
    parser.add_argument('--vertical-align', choices=['top', 'center', 'bottom'], default='center',
                        help='Vertical alignment of captions (default: center)')
    parser.add_argument('--vertical-offset', type=float, default=0.25,
                        help='Vertical offset from alignment position (default: 0.25)')
    parser.add_argument('--no-animation', action='store_true',
                        help='Disable fade-in animation')
    
    args = parser.parse_args()
    
    # Validate input file
    if not os.path.exists(args.input):
        print(f"Error: Input video file not found: {args.input}")
        return
    
    # Create caption burner
    burner = CaptionBurner(
        input_video=args.input,
        output_video=args.output,
        template=args.template,
        font_size=args.font_size,
        font_family=args.font_family,
        vertical_align=args.vertical_align,
        vertical_offset=args.vertical_offset,
        enable_animation=not args.no_animation
    )
    
    # Burn captions
    burner.burn_captions()


if __name__ == "__main__":
    main()