import os
import sys
import logging
from gui.app import App

def setup_directories() -> None:
    """Ensures necessary operational directories exist."""
    for folder in ["database", "reports", "quarantine", "logs", "assets"]:
        os.makedirs(folder, exist_ok=True)

def generate_fallback_icon() -> None:
    """Generates a default app icon using Pillow if not present, preventing PyInstaller failures."""
    icon_path = os.path.join("assets", "icon.ico")
    if os.path.exists(icon_path):
        return

    try:
        from PIL import Image, ImageDraw
        
        # Create a basic shield icon
        img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Draw shield shape
        # Coordinates: top-left curves down, bottoms meet in a point
        shield_points = [
            (40, 40), (216, 40), (216, 120), 
            (128, 220), (40, 120), (40, 40)
        ]
        # Draw dark-blue shield
        draw.polygon(shield_points, fill="#1e293b", outline="#3b82f6", width=8)
        
        # Draw a checkmark inside the shield
        checkmark_points = [
            (88, 120), (118, 150), (168, 90)
        ]
        draw.line(checkmark_points, fill="#10b981", width=14, joint="round")
        
        # Save as ICO (supports multiple sizes)
        # Resize to standard sizes
        sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
        icon_images = [img.resize(size, Image.Resampling.LANCZOS) for size in sizes]
        
        icon_images[-1].save(
            icon_path, format="ICO", sizes=[(i.width, i.height) for i in icon_images]
        )
        print("Successfully generated fallback shield icon in assets/icon.ico")
    except ImportError:
        print("Pillow not installed. Skipping automatic icon generation.")
    except Exception as e:
        print(f"Error generating fallback icon: {e}")

def main() -> None:
    """Application main startup routine."""
    # 1. Establish project directory folders
    setup_directories()
    
    # 2. Try to make visual assets
    generate_fallback_icon()

    # 3. Setup system logger
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    logger = logging.getLogger("LiteGuardMain")
    logger.info("Initializing LiteGuard - Virus File Scanner...")

    try:
        # 4. Spin up CustomTkinter shell
        app = App()
        logger.info("Running application window mainloop.")
        app.mainloop()
    except Exception as e:
        logger.critical(f"Unhandled critical crash in main loop: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
