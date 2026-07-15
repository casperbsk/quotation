import sys
import io
from pathlib import Path

from playwright.sync_api import sync_playwright
from PIL import Image

VIEWPORT_WIDTH = 500
OUTPUT_WIDTH = 860
MAX_SECTION_HEIGHT = 2000
JPEG_QUALITY = 90


def render_full_page(html_path: Path) -> Image.Image:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": VIEWPORT_WIDTH, "height": 1000},
            device_scale_factor=2,
        )
        page.goto(html_path.resolve().as_uri())
        page.wait_for_load_state("networkidle")
        screenshot_bytes = page.screenshot(full_page=True)
        browser.close()

    img = Image.open(io.BytesIO(screenshot_bytes)).convert("RGB")

    scale = OUTPUT_WIDTH / img.width
    resized = img.resize((OUTPUT_WIDTH, round(img.height * scale)), Image.LANCZOS)
    return resized


def save_sections(img: Image.Image, out_dir: Path) -> list[Path]:
    total_height = img.height
    num_sections = max(1, -(-total_height // MAX_SECTION_HEIGHT))  # ceil div
    section_height = -(-total_height // num_sections)  # even split, ceil div

    paths = []
    for i in range(num_sections):
        top = i * section_height
        bottom = min(top + section_height, total_height)
        section = img.crop((0, top, img.width, bottom))
        section_path = out_dir / f"section-{i + 1:02d}.jpg"
        section.save(section_path, "JPEG", quality=JPEG_QUALITY)
        paths.append(section_path)
    return paths


def main():
    if len(sys.argv) < 2:
        print("사용법: python scripts/convert-to-images.py output/[상품명].html")
        sys.exit(1)

    html_path = Path(sys.argv[1])
    if not html_path.exists():
        print(f"파일을 찾을 수 없습니다: {html_path}")
        sys.exit(1)

    product_name = html_path.stem
    out_dir = html_path.parent / f"{product_name}-images"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"'{html_path.name}' 렌더링 중...")
    full_img = render_full_page(html_path)

    full_path = out_dir / "full.jpg"
    full_img.save(full_path, "JPEG", quality=JPEG_QUALITY)
    print(f"저장됨: {full_path}")

    section_paths = save_sections(full_img, out_dir)
    for p in section_paths:
        print(f"저장됨: {p}")

    print(f"\n완료! 총 {len(section_paths)}개 섹션 이미지 생성 ({out_dir})")


if __name__ == "__main__":
    main()
