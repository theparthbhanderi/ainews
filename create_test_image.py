from PIL import Image, ImageDraw, ImageFont
import os

img = Image.new('RGB', (800, 200), color = (255, 255, 255))
d = ImageDraw.Draw(img)

# Try to use a default font, or rely on PIL's default basic font
d.text((50, 80), "BREAKING NEWS: NASA discovers alien civilization on Mars", fill=(0,0,0), font=None, font_size=24 if hasattr(ImageFont, 'truetype') else None)

img.save('test_screenshot.png')
print("Saved test_screenshot.png")
