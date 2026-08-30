import io
import math
import os
import zlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from genealogy.models import Marriage, ParentChild


BACKGROUND = "#FFF8ED"
PDF_BACKGROUND = "#FFFFFF"
SURFACE = "#FFFFFF"
PRIMARY = "#8F2D2D"
TEXT = "#2D2118"
SECONDARY = "#69594D"
BORDER = "#D9C9B7"
CONNECTOR = "#8E7C6D"
MAX_PDF_IMAGE_BYTES = 8 * 1024 * 1024
MAX_PDF_IMAGE_PIXELS = 60_000_000


def _font(size, bold=False):
    windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    candidates = [
        windows_fonts / ("seguisb.ttf" if bold else "segoeui.ttf"),
        windows_fonts / ("arialbd.ttf" if bold else "arial.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def _spouse_names(person):
    marriages = Marriage.objects.filter(spouse_one=person) | Marriage.objects.filter(spouse_two=person)
    spouse_relations = []
    for marriage in marriages.select_related("spouse_one", "spouse_two"):
        spouse = marriage.other_spouse(person)
        if spouse.deleted_at is None:
            spouse_relations.append((marriage, spouse))
    spouse_relations.sort(key=lambda relation: (relation[0].wife_order, relation[1].full_name.casefold()))
    wife_count = sum(
        1
        for marriage, spouse in spouse_relations
        if marriage.wife is not None and marriage.wife.pk == spouse.pk
    )
    names = []
    for marriage, spouse in spouse_relations:
        label = (
            marriage.wife_order_label
            if wife_count > 1 and marriage.wife is not None and marriage.wife.pk == spouse.pk
            else ""
        )
        names.append(f"{label}: {spouse.full_name}" if label else spouse.full_name)
    return names


def _tree_rows(root):
    rows = []
    seen = set()

    def walk(person, depth, parent_index=None, relationship_type=None):
        if person.pk in seen or person.deleted_at is not None:
            return
        seen.add(person.pk)
        spouses = _spouse_names(person)
        label = person.full_name
        if relationship_type == ParentChild.RelationshipType.ADOPTIVE:
            label += "  (Con nuôi)"
        if spouses:
            label += "  —  " + " / ".join(spouses)
        index = len(rows)
        rows.append({
            "person": person,
            "depth": depth,
            "parent_index": parent_index,
            "relationship_type": relationship_type,
            "label": label,
        })
        links = ParentChild.objects.filter(
            parent=person, child__deleted_at__isnull=True, child__is_clan_member=True
        ).select_related("child").order_by("child__birth_year", "child__full_name")
        for link in links:
            walk(link.child, depth + 1, index, link.relationship_type)

    walk(root, 0)
    return rows


def _draw_connector_segment(draw, start, end, *, dashed=False):
    if not dashed:
        draw.line((*start, *end), fill=CONNECTOR, width=3)
        return
    x1, y1 = start
    x2, y2 = end
    length = abs(x2 - x1) + abs(y2 - y1)
    if not length:
        return
    dx = (x2 - x1) / length
    dy = (y2 - y1) / length
    offset = 0
    while offset < length:
        dash_end = min(offset + 10, length)
        draw.line(
            (
                x1 + dx * offset,
                y1 + dy * offset,
                x1 + dx * dash_end,
                y1 + dy * dash_end,
            ),
            fill=CONNECTOR,
            width=3,
        )
        offset += 17


def _wrap_text(draw, text, font, max_width):
    lines = []
    current = ""
    for word in text.split():
        candidate = word if not current else f"{current} {word}"
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
            current = ""
        if draw.textbbox((0, 0), word, font=font)[2] <= max_width:
            current = word
        else:
            fragment = ""
            for character in word:
                candidate = fragment + character
                if fragment and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
                    lines.append(fragment)
                    fragment = character
                else:
                    fragment = candidate
            current = fragment
    if current:
        lines.append(current)
    return lines or [""]


def build_tree_png(root, clan_name):
    rows = _tree_rows(root)
    width = 1500
    top = 170
    bottom = 70
    title_font = _font(44, bold=True)
    heading_font = _font(26, bold=True)
    body_font = _font(22)
    small_font = _font(18)

    measuring_draw = ImageDraw.Draw(Image.new("RGB", (1, 1), BACKGROUND))
    current_y = top
    for row in rows:
        row["x"] = 70 + min(row["depth"], 16) * 64
        available = max(280, width - 70 - row["x"] - 40)
        row["label_lines"] = _wrap_text(measuring_draw, row["label"], heading_font, available)
        row["details"] = row["person"].lifespan
        if row["person"].memorial_date_label:
            row["details"] += f" · {row['person'].memorial_date_label}"
        row["card_height"] = max(78, 18 + len(row["label_lines"]) * 32 + 26)
        row["y"] = current_y
        current_y += row["card_height"] + 18
    height = max(420, current_y + bottom)
    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)

    draw.text((60, 42), clan_name, fill=PRIMARY, font=title_font)
    subtitle = "Toàn cây" if root else "Cây gia phả"
    if root:
        subtitle = f"Nhánh bắt đầu từ {root.full_name}"
    draw.text((62, 105), subtitle, fill=SECONDARY, font=body_font)
    draw.line((60, 146, width - 60, 146), fill=BORDER, width=2)

    for row in rows:
        x, y, card_height = row["x"], row["y"], row["card_height"]
        if row["parent_index"] is not None:
            parent = rows[row["parent_index"]]
            parent_x, parent_y = parent["x"], parent["y"]
            joint_x = max(42, x - 30)
            dashed = row["relationship_type"] == ParentChild.RelationshipType.ADOPTIVE
            _draw_connector_segment(
                draw,
                (parent_x + 22, parent_y + parent["card_height"]),
                (parent_x + 22, y - 8),
                dashed=dashed,
            )
            _draw_connector_segment(
                draw, (parent_x + 22, y - 8), (joint_x, y - 8), dashed=dashed
            )
            _draw_connector_segment(
                draw, (joint_x, y - 8), (joint_x, y + card_height // 2), dashed=dashed
            )
            _draw_connector_segment(
                draw, (joint_x, y + card_height // 2), (x, y + card_height // 2), dashed=dashed
            )

        card_right = width - 70
        draw.rounded_rectangle((x, y, card_right, y + card_height), radius=12, fill=SURFACE, outline=BORDER, width=2)
        for line_index, line in enumerate(row["label_lines"]):
            draw.text((x + 20, y + 8 + line_index * 32), line, fill=TEXT, font=heading_font)
        details_y = y + 12 + len(row["label_lines"]) * 32
        draw.text((x + 20, details_y), row["details"], fill=SECONDARY, font=small_font)

    if not rows:
        draw.text((60, 190), "Chưa có dữ liệu để xuất.", fill=SECONDARY, font=heading_font)
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _pdf_number(value):
    return f"{value:.4f}".rstrip("0").rstrip(".")


def _build_lossless_image_pdf(image, resolution):
    """Embed an RGB image with Flate compression and no viewer interpolation."""
    width, height = image.size
    page_width = width * 72.0 / resolution
    page_height = height * 72.0 / resolution
    image_data = zlib.compress(image.tobytes(), level=9)
    page_width_text = _pdf_number(page_width)
    page_height_text = _pdf_number(page_height)
    content = (
        f"q {page_width_text} 0 0 {page_height_text} 0 0 cm /Im0 Do Q\n"
    ).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width_text} {page_height_text}] "
            "/Resources << /ProcSet [/PDF /ImageC] /XObject << /Im0 4 0 R >> >> "
            "/Contents 5 0 R >>"
        ).encode("ascii"),
        (
            f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
            "/ColorSpace /DeviceRGB /BitsPerComponent 8 /Interpolate false "
            f"/Filter /FlateDecode /Length {len(image_data)} >>\nstream\n"
        ).encode("ascii")
        + image_data
        + b"\nendstream",
        f"<< /Length {len(content)} >>\nstream\n".encode("ascii")
        + content
        + b"endstream",
    ]

    output = io.BytesIO()
    output.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for object_number, body in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(f"{object_number} 0 obj\n".encode("ascii"))
        output.write(body)
        output.write(b"\nendobj\n")
    xref_offset = output.tell()
    output.write(f"xref\n0 {len(objects)+1}\n".encode("ascii"))
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.write(
        (
            f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return output.getvalue()


def build_tree_pdf_from_png(payload, resolution=144.0):
    """Wrap the browser-rendered tree snapshot in a one-page PDF."""
    if not payload or len(payload) > MAX_PDF_IMAGE_BYTES:
        raise ValueError("Ảnh sơ đồ trống hoặc vượt quá 8 MB.")
    if not math.isfinite(resolution) or not 0.0 < resolution <= 288.0:
        raise ValueError("Độ phân giải PDF không hợp lệ.")

    # Các phiên bản giao diện cũ gửi 72 * scale làm DPI. Với cây lớn,
    # scale có thể nhỏ hơn 1 để giới hạn canvas, dẫn đến DPI dưới 72.
    # Chuẩn hóa giá trị đó thay vì từ chối, nhằm giữ trọn sơ đồ trên
    # một trang PDF và tương thích với client đang bị cache.
    resolution = max(72.0, resolution)

    try:
        with Image.open(io.BytesIO(payload)) as source:
            if source.format != "PNG":
                raise ValueError("Dữ liệu sơ đồ phải là ảnh PNG.")
            width, height = source.size
            if width < 1 or height < 1 or width * height > MAX_PDF_IMAGE_PIXELS:
                raise ValueError("Kích thước sơ đồ không hợp lệ hoặc quá lớn.")
            source.load()
            if source.mode in ("RGBA", "LA") or "transparency" in source.info:
                rgba = source.convert("RGBA")
                image = Image.new("RGB", rgba.size, PDF_BACKGROUND)
                image.paste(rgba, mask=rgba.getchannel("A"))
            else:
                image = source.convert("RGB")
    except (Image.DecompressionBombError, OSError, SyntaxError) as exc:
        raise ValueError("Không đọc được ảnh sơ đồ.") from exc

    return _build_lossless_image_pdf(image, resolution)
