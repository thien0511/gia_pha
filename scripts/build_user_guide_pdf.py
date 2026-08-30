"""Tạo bản PDF tải xuống từ nội dung hướng dẫn dùng chung."""

from pathlib import Path
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genealogy.user_guide import GUIDE_META, GUIDE_SECTIONS, QUICK_START


OUTPUT = ROOT / "docs" / "HUONG_DAN_SU_DUNG_GIA_PHA.pdf"
FONT_DIR = Path("C:/Windows/Fonts")
INK = colors.HexColor("#2D2118")
NAVY = colors.HexColor("#0B2545")
BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#1F4D78")
MUTED = colors.HexColor("#69594D")
GOLD = colors.HexColor("#A86616")
PALE_GOLD = colors.HexColor("#FFF0CF")
PALE_RED = colors.HexColor("#FDECEF")
RED = colors.HexColor("#9B1C1C")
PAGE_WIDTH, PAGE_HEIGHT = letter


def register_fonts():
    pdfmetrics.registerFont(TTFont("Arial", FONT_DIR / "arial.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-Bold", FONT_DIR / "arialbd.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-Italic", FONT_DIR / "ariali.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-BoldItalic", FONT_DIR / "arialbi.ttf"))
    pdfmetrics.registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )


class GuideDocTemplate(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "GuideH1":
            key = getattr(flowable, "_bookmark_name", None)
            if key:
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(flowable.getPlainText(), key, level=0, closed=False)


def draw_cover_page(canvas, doc):
    canvas.saveState()
    canvas.setTitle(GUIDE_META["title"])
    canvas.setAuthor("Ứng dụng Gia phả")
    canvas.setFont("Arial", 9)
    canvas.setFillColor(MUTED)
    canvas.drawCentredString(PAGE_WIDTH / 2, 0.48 * inch, "Tài liệu sử dụng nội bộ gia đình")
    canvas.restoreState()


def draw_content_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9C9B7"))
    canvas.setLineWidth(0.5)
    canvas.line(0.78 * inch, PAGE_HEIGHT - 0.58 * inch, PAGE_WIDTH - 0.78 * inch, PAGE_HEIGHT - 0.58 * inch)
    canvas.setFont("Arial-Bold", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(0.78 * inch, PAGE_HEIGHT - 0.46 * inch, "SỔ TAY GIA PHẢ")
    canvas.setFont("Arial", 8)
    canvas.drawRightString(PAGE_WIDTH - 0.78 * inch, PAGE_HEIGHT - 0.46 * inch, "HƯỚNG DẪN SỬ DỤNG")
    canvas.drawCentredString(PAGE_WIDTH / 2, 0.43 * inch, f"Cập nhật 30/08/2026  |  Trang {doc.page}")
    canvas.restoreState()


def make_styles():
    base = getSampleStyleSheet()
    return {
        "body": ParagraphStyle(
            "GuideBody",
            parent=base["BodyText"],
            fontName="Arial",
            fontSize=10.8,
            leading=15,
            textColor=INK,
            spaceAfter=6,
        ),
        "cover_kicker": ParagraphStyle(
            "CoverKicker",
            fontName="Arial-Bold",
            fontSize=11,
            leading=14,
            textColor=GOLD,
            alignment=TA_CENTER,
            tracking=1.5,
            spaceAfter=18,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            fontName="Arial-Bold",
            fontSize=28,
            leading=34,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            fontName="Arial",
            fontSize=14,
            leading=20,
            textColor=DARK_BLUE,
            alignment=TA_CENTER,
            spaceAfter=34,
        ),
        "cover_meta": ParagraphStyle(
            "CoverMeta",
            fontName="Arial-Italic",
            fontSize=10.5,
            leading=15,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=7,
        ),
        "h1": ParagraphStyle(
            "GuideH1",
            fontName="Arial-Bold",
            fontSize=16,
            leading=20,
            textColor=BLUE,
            spaceBefore=16,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "GuideH2",
            fontName="Arial-Bold",
            fontSize=12.5,
            leading=16,
            textColor=DARK_BLUE,
            spaceBefore=10,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "summary": ParagraphStyle(
            "GuideSummary",
            fontName="Arial-Italic",
            fontSize=10.8,
            leading=15,
            textColor=MUTED,
            spaceAfter=8,
        ),
        "list": ParagraphStyle(
            "GuideList",
            fontName="Arial",
            fontSize=10.8,
            leading=15,
            textColor=INK,
            leftIndent=0,
            firstLineIndent=0,
            spaceAfter=3,
        ),
        "toc": ParagraphStyle(
            "GuideToc",
            fontName="Arial",
            fontSize=10.8,
            leading=15,
            textColor=NAVY,
            spaceAfter=5,
        ),
        "callout": ParagraphStyle(
            "GuideCallout",
            fontName="Arial",
            fontSize=10.3,
            leading=14,
            textColor=INK,
        ),
    }


def numbered_list(items, styles):
    return ListFlowable(
        [ListItem(Paragraph(item, styles["list"]), leftIndent=12) for item in items],
        bulletType="1",
        start="1",
        leftIndent=23,
        bulletFontName="Arial-Bold",
        bulletFontSize=10.8,
        bulletColor=NAVY,
        bulletOffsetY=1,
        spaceAfter=7,
    )


def bullet_list(items, styles):
    return ListFlowable(
        [ListItem(Paragraph(item, styles["list"]), leftIndent=12) for item in items],
        bulletType="bullet",
        bulletChar="•",
        leftIndent=22,
        bulletFontName="Arial",
        bulletFontSize=11,
        bulletColor=BLUE,
        bulletOffsetY=1,
        spaceAfter=7,
    )


def callout(label, text, styles, *, warning=False):
    content = Paragraph(f"<b>{label}:</b> {text}", styles["callout"])
    table = Table([[content]], colWidths=[6.5 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_RED if warning else PALE_GOLD),
                ("BOX", (0, 0), (-1, -1), 0, colors.transparent),
                ("LINEBEFORE", (0, 0), (0, -1), 4, RED if warning else GOLD),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return [Spacer(1, 5), table, Spacer(1, 8)]


def anchored_heading(text, anchor, styles):
    paragraph = Paragraph(text, styles["h1"])
    paragraph._bookmark_name = anchor
    return paragraph


def build_pdf():
    register_fonts()
    styles = make_styles()
    frame = Frame(0.78 * inch, 0.68 * inch, 6.94 * inch, 9.62 * inch, id="content")
    first_template = PageTemplate(id="cover", frames=[frame], onPage=draw_cover_page)
    content_template = PageTemplate(id="content", frames=[frame], onPage=draw_content_page)
    document = GuideDocTemplate(
        str(OUTPUT),
        pagesize=letter,
        pageTemplates=[first_template, content_template],
        title=GUIDE_META["title"],
        author="Ứng dụng Gia phả",
        subject=GUIDE_META["subtitle"],
    )

    story = [
        Spacer(1, 1.55 * inch),
        Paragraph("SỔ TAY THAO TÁC", styles["cover_kicker"]),
        Paragraph(GUIDE_META["title"], styles["cover_title"]),
        Paragraph(GUIDE_META["subtitle"], styles["cover_subtitle"]),
        Paragraph("Dành cho thành viên và quản trị viên gia đình", styles["cover_meta"]),
        Paragraph(f'{GUIDE_META["version"]}  •  {GUIDE_META["updated"]}', styles["cover_meta"]),
        NextPageTemplate("content"),
        PageBreak(),
        anchored_heading("Bắt đầu trong 4 bước", "quick-start", styles),
        numbered_list(QUICK_START, styles),
    ]
    story.extend(
        callout(
            "Ghi nhớ",
            "Thành viên chỉ xem dữ liệu. Quản trị viên có thêm quyền chỉnh sửa, quản lý tài khoản và sao lưu.",
            styles,
        )
    )
    story.append(anchored_heading("Nội dung chính", "noi-dung", styles))
    for section in GUIDE_SECTIONS:
        story.append(
            Paragraph(
                f'<link href="#{section["id"]}" color="#0B2545">{section["title"]}</link>',
                styles["toc"],
            )
        )

    for section in GUIDE_SECTIONS:
        top_blocks = [
            anchored_heading(section["title"], section["id"], styles),
            Paragraph(section["summary"], styles["summary"]),
        ]
        if section.get("admin_only"):
            top_blocks.extend(callout("Phạm vi", "Nội dung này chỉ dành cho quản trị viên gia đình.", styles))
        if section.get("steps") and not section.get("bullets"):
            top_blocks.extend(
                [
                    Paragraph("Các bước thực hiện", styles["h2"]),
                    numbered_list(section["steps"], styles),
                ]
            )
        story.append(KeepTogether(top_blocks))
        if section.get("steps"):
            if section.get("bullets"):
                story.append(
                    KeepTogether(
                        [
                            Paragraph("Các bước thực hiện", styles["h2"]),
                            numbered_list(section["steps"], styles),
                        ]
                    )
                )
        if section.get("bullets"):
            story.append(
                KeepTogether(
                    [
                        Paragraph("Điểm cần biết", styles["h2"]),
                        bullet_list(section["bullets"], styles),
                    ]
                )
            )
        if section.get("note"):
            story.extend(callout("Ghi nhớ", section["note"], styles))
        if section.get("warning"):
            story.extend(callout("Quan trọng", section["warning"], styles, warning=True))

    story.extend(
        [
            anchored_heading("Khi cần hỗ trợ", "ho-tro", styles),
            Paragraph(
                "Hãy cho quản trị viên biết bạn đang ở màn hình nào, thao tác vừa thực hiện và thông báo lỗi đang thấy. "
                "Không gửi mã PIN hoặc tệp sao lưu qua nơi công cộng.",
                styles["body"],
            ),
        ]
    )
    story.extend(
        callout(
            "Tài liệu",
            "Có thể mở hướng dẫn trong ứng dụng hoặc tải bản PDF để lưu trên điện thoại, máy tính hay USB.",
            styles,
        )
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.build(story)
    print(OUTPUT)


if __name__ == "__main__":
    build_pdf()
