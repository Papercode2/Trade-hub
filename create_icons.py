from PIL import Image, ImageDraw, ImageFont
import os

print("🎨 Starting icon generation for Trader's Hub...")

# Create icons directory if it doesn't exist
icons_dir = 'trading/static/trading/icons'
os.makedirs(icons_dir, exist_ok=True)
print(f"📁 Icons will be saved to: {icons_dir}")

# Icon sizes needed
sizes = [72, 96, 128, 144, 152, 192, 384, 512]
print(f"📏 Generating icons in sizes: {sizes}")

for size in sizes:
    try:
        # Create a blue square with gradient effect
        img = Image.new('RGB', (size, size), color='#2563eb')
        draw = ImageDraw.Draw(img)
        
        # Draw a white circle in the background for contrast
        circle_margin = size // 6
        draw.ellipse(
            [circle_margin, circle_margin, size - circle_margin, size - circle_margin], 
            fill='white'
        )
        
        # Draw "T" in blue
        try:
            # Try to use Arial font (common on Windows)
            font_size = size // 2
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            try:
                # Try another common Windows font
                font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", font_size)
            except:
                # Fallback to default font
                print(f"⚠️  Using default font for size {size}")
                font = ImageFont.load_default()
        
        # Get text size and position
        text = "T"
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # Center the text
        position = ((size - text_width) // 2, (size - text_height) // 2)
        
        # Draw the text
        draw.text(position, text, fill='#2563eb', font=font)
        
        # Save the icon
        output_path = f'{icons_dir}/icon-{size}.png'
        img.save(output_path)
        print(f"✅ Created icon-{size}.png")
        
    except Exception as e:
        print(f"❌ Error creating icon-{size}.png: {e}")

print(f"\n🎉 All icons created successfully in: {icons_dir}")
print("📱 Your PWA icons are now ready!")