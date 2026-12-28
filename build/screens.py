"""Turn data room files into pictures for the README: python3 build/screens.py   (needs LibreOffice and pdftoppm)"""
import subprocess
import tempfile
from pathlib import Path

import openpyxl
from openpyxl.worksheet.properties import PageSetupProperties
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "valves-order": ("valves", "04 Sales/Purchase order 8816.pdf"), "software-agreement": ("software", "04 Customers/Project agreement, Tarn Logistics.pdf"),
    "food-stock": ("food", "05 Operations/Finished stock by batch.xlsx"), "contractor-changes": ("contractor", "04 Jobs/Change orders.xlsx"),
    "contractor-pay": ("contractor", "06 Company/Pay list, office.xlsx"), "contractor-ebitda": ("contractor", "03 Price schedules/Adjusted EBITDA.xlsx"),
    "haulage-lease": ("haulage", "05 Fleet/Lease agreement, Quill Leasing.pdf"),
}


def picture(source: Path, target: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="screen_", ignore_cleanup_errors=True) as work:
        pdf = source
        if source.suffix == ".xlsx":
            book = openpyxl.load_workbook(source)
            for sheet in book:  # print every column on one page
                sheet.page_setup.orientation, sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = "landscape", 1, 0
                sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
            book.save(f"{work}/{source.name}")
            subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{work}/profile", "--convert-to", "pdf", "--outdir", work, f"{work}/{source.name}"], check=True, capture_output=True, timeout=120)
            pdf = Path(work) / (source.stem + ".pdf")
        subprocess.run(["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "1", "-singlefile", str(pdf), f"{work}/page"], check=True, timeout=60)
        page = Image.open(f"{work}/page.png").convert("RGB")
    left, top, right, bottom = ImageChops.difference(page, Image.new("RGB", page.size, page.getpixel((2, 2)))).getbbox()
    page.crop((max(0, left - 40), max(0, top - 40), min(page.width, right + 40), min(page.height, bottom + 40))).save(target, optimize=True)


if __name__ == "__main__":
    out = ROOT / "media" / "files"
    out.mkdir(parents=True, exist_ok=True)
    for name, (case, file) in FILES.items():
        picture(ROOT / "cases" / case / "room" / file, out / f"{name}.png")
        print(name, Image.open(out / f"{name}.png").size, flush=True)
