
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUTPUT_PATH = Path(
    "data/raw/scanned_facility_policy.pdf"
)


def main():
    image = Image.new(
        "RGB",
        (1654, 2339),
        "white",
    )

    draw = ImageDraw.Draw(image)

    font = ImageFont.truetype(
        "arial.ttf",
        36,
    )

    title_font = ImageFont.truetype(
        "arial.ttf",
        54,
    )

    draw.text(
        (100, 100),
        "FACILITY ACCESS POLICY",
        fill="black",
        font=title_font,
    )

    lines = [
        "Department: Operations",
        "Policy Reference: FAC-2026-08",
        "",
        "Facility access hours: 8 AM to 8 PM.",
        "",
        "All visitors must register at reception.",
        "",
        "Temporary visitor passes expire after 24 hours.",
        "",
        "Restricted areas require supervisor approval.",
        "",
        "Lost access cards must be reported immediately.",
        "",
        "Security inspections occur every 30 days.",
    ]

    y = 230

    for line in lines:
        draw.text(
            (100, y),
            line,
            fill="black",
            font=font,
        )

        y += 80

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    image.save(
        OUTPUT_PATH,
        "PDF",
        resolution=200,
    )

    print(
        f"Scanned PDF generated: {OUTPUT_PATH}"
    )


if __name__ == "__main__":
    main()
