import os
from fpdf import FPDF

BLUE = (41, 65, 122)
LIGHT_BLUE = (215, 225, 242)
DARK = (40, 40, 40)
GRAY = (100, 100, 100)
WHITE = (255, 255, 255)
BORDER = (170, 185, 210)
HDR_BG = (230, 237, 248)

_FONT_REG = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "C:/Windows/Fonts/arial.ttf",
]
_FONT_BOLD = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def _tr(text: str) -> str:
    return text.translate(str.maketrans("ăâîșțĂÂÎȘȚşţŞŢ", "aaisstaistastst"))


class EFacturaPDF(FPDF):

    def __init__(self, data: dict):
        super().__init__("P", "mm", "A4")
        self.data = data
        self._uni = False
        self._init_fonts()
        self.set_auto_page_break(True, 10)
        self.set_margins(8, 8, 8)

    # ── font helpers ────────────────────────────────────────────
    def _init_fonts(self):
        for p in _FONT_REG:
            if os.path.exists(p):
                try:
                    self.add_font("F", "", p)
                    self._uni = True
                    break
                except Exception:
                    pass
        if self._uni:
            for p in _FONT_BOLD:
                if os.path.exists(p):
                    try:
                        self.add_font("F", "B", p)
                        break
                    except Exception:
                        pass

    def _f(self, style="", sz=6.5):
        self.set_font("F" if self._uni else "Helvetica", style, sz)

    def _t(self, text):
        return str(text) if self._uni else _tr(str(text))

    # ── low-level drawing helpers ───────────────────────────────
    def _put(self, x, y, w, text, style="", sz=6.5, color=DARK, align="L"):
        self.set_xy(x, y)
        self.set_text_color(*color)
        self._f(style, sz)
        self.cell(w, 3.2, self._t(text), align=align)
        return y + 3.2

    def _pair(self, x, y, w, label, value, lw=28):
        """label (gray, small) then value (dark) on one line."""
        self.set_xy(x, y)
        self.set_text_color(*GRAY)
        self._f("", 5.5)
        self.cell(lw, 3, self._t(label))
        self.set_text_color(*DARK)
        self._f("", 6.5)
        self.cell(w - lw, 3, self._t(value))
        return y + 3.2

    def _vpair(self, x, y, w, value, label):
        """value (dark) then label (gray) on one line."""
        self.set_xy(x, y)
        self.set_text_color(*DARK)
        self._f("", 6.5)
        vw = min(self.get_string_width(self._t(value)) + 2, w * 0.65)
        self.cell(vw, 3, self._t(value))
        self.set_text_color(*GRAY)
        self._f("", 5.5)
        self.cell(w - vw, 3, self._t(label))
        return y + 3.2

    # ── 3-column header ────────────────────────────────────────
    def _draw_header(self):
        pw = self.w - self.l_margin - self.r_margin
        lx = self.l_margin
        lw = 62
        cx = lx + lw
        cw = 60
        rx = cx + cw
        rw = pw - lw - cw

        y0 = self.get_y()

        y_l = self._draw_party_col(lx, y0, lw, self.data["supplier"], "VANZATOR")
        y_c = self._draw_center_col(cx, y0, cw)
        y_r = self._draw_party_col(rx, y0, rw, self.data["customer"], "CUMPARATOR")

        self.set_y(max(y_l, y_c, y_r) + 1)

    def _draw_party_col(self, x, y0, w, p, title):
        h = 3.0
        y = y0

        y = self._put(x, y, w, title, "B", 6.5, BLUE)
        y = self._vpair(x, y, w, p["name"], "Nume")
        y = self._pair(x, y, w, "Nr. inregistrare", p["registration_number"])

        y = self._put(x, y + 0.5, w, "Informatii juridice", "B", 6, BLUE)
        y = self._vpair(x, y, w, p["name"], "Denumire")
        y = self._put(x, y, w, p["tax_id"], "", 6.5, DARK)
        y = self._pair(x, y, w, "Strada", p["street"])
        y = self._vpair(x, y, w, p["city"], "Oras")
        y = self._vpair(x, y, w, p["county"], "Regiune")
        y = self._put(x, y, w, "Cod", "", 5.5, GRAY)
        y = self._vpair(x, y, w, p["country_code"], "Tara")
        return y

    def _draw_center_col(self, x, y0, w):
        y = y0
        y = self._put(x, y, w, "RO eFactura", "B", 14, BLUE, "C")
        y += 1
        d = self.data

        self.set_xy(x, y)
        self.set_text_color(*DARK)
        self._f("B", 9)
        nw = self.get_string_width(self._t(d["invoice_number"])) + 2
        self.cell(nw, 3.5, self._t(d["invoice_number"]))
        self.set_text_color(*GRAY)
        self._f("", 5.5)
        self.cell(w - nw, 3.5, self._t("Nr. factura"))
        y += 4.5

        y = self._pair(x, y, w, "Data emitere", d["issue_date"])
        y = self._pair(x, y, w, "Data scadenta", d["due_date"])
        y = self._pair(x, y, w, "Moneda facturii", d["currency"])

        self.set_xy(x, y)
        self.set_text_color(*DARK)
        self._f("", 6.5)
        self.cell(12, 3, self._t(d["invoice_type_code"]))
        self.set_text_color(*GRAY)
        self._f("", 5.5)
        self.cell(w - 12, 3, self._t("Codul tipului facturii"))
        y += 3.2

        return y

    # ── totals 4×2 grid ────────────────────────────────────────
    def _draw_totals(self):
        t = self.data["totals"]
        cur = self.data["currency"]
        pw = self.w - self.l_margin - self.r_margin
        cw = pw / 4
        ch = 10
        x0 = self.l_margin
        y0 = self.get_y()

        self.set_draw_color(*BORDER)
        self.set_line_width(0.2)

        r1 = [
            ("TOTAL NET", f"{t['line_extension']:.2f}"),
            ("VALOARE TOTALA\nfara TVA", f"{t['tax_exclusive']:.2f}"),
            ("TOTAL TAXE\nSUPLIMENTARE", ""),
            ("VALOARE TOTALA\ncu TVA", f"{t['tax_inclusive']:.2f}"),
        ]
        r2 = [
            ("SUMA PLATITA", ""),
            ("TOTAL DEDUCERI", ""),
            ("VALOARE DE\nROTUNJIRE", ""),
            ("TOTAL PLATA", f"{t['payable']:.2f}"),
        ]
        for row_idx, row in enumerate([r1, r2]):
            ry = y0 + row_idx * ch
            for i, (label, val) in enumerate(row):
                cx = x0 + i * cw
                self.rect(cx, ry, cw, ch, "D")
                self.set_xy(cx + 0.8, ry + 0.5)
                self.set_text_color(*GRAY)
                self._f("", 5)
                self.multi_cell(cw - 1.6, 2.2, self._t(label), align="C")
                if val:
                    self.set_xy(cx + 0.8, ry + ch - 4)
                    self.set_text_color(*DARK)
                    self._f("B", 7.5)
                    self.cell(cw - 1.6, 3, self._t(val), align="C")

        y = y0 + 2 * ch + 1
        self.set_xy(x0, y)
        self.set_text_color(*DARK)
        self._f("B", 8)
        self.cell(28, 4, self._t(f"{t['tax_amount']:.2f} {cur}"))
        self.set_text_color(*GRAY)
        self._f("", 6.5)
        self.cell(30, 4, self._t("TOTAL TVA"))
        self.set_xy(x0 + 65, y)
        self.set_text_color(*GRAY)
        self._f("", 5.5)
        tax = self.data["tax"]
        self.cell(15, 4, self._t("Cota TVA"))
        self.set_text_color(*DARK)
        self._f("", 6.5)
        self.cell(15, 4, self._t(f"{tax['percent']:.2f}"))
        self.set_y(y + 5)

    # ── generic bordered table ─────────────────────────────────
    def _table(self, title, headers, col_w, rows, hdr_h=7, row_h=4.5):
        x0 = self.l_margin
        y = self.get_y()

        self.set_fill_color(*HDR_BG)
        self.set_text_color(*BLUE)
        self._f("B", 6.5)
        self.set_xy(x0, y)
        self.cell(sum(col_w), 4.5, self._t(title), fill=True)
        y += 4.5

        self.set_draw_color(*BORDER)
        self.set_line_width(0.15)
        self.set_fill_color(*LIGHT_BLUE)
        self.set_text_color(*DARK)
        self._f("B", 5)

        for i, h in enumerate(headers):
            cx = x0 + sum(col_w[:i])
            self.set_xy(cx, y)
            self.rect(cx, y, col_w[i], hdr_h, "DF")
            self.set_xy(cx + 0.4, y + 0.3)
            self.multi_cell(col_w[i] - 0.8, 2.2, self._t(h), align="C")

        yr = y + hdr_h
        self._f("", 5.5)
        self.set_fill_color(*WHITE)
        for row in rows:
            for i, val in enumerate(row):
                cx = x0 + sum(col_w[:i])
                self.set_xy(cx, yr)
                self.rect(cx, yr, col_w[i], row_h, "D")
                self.set_text_color(*DARK)
                self.set_xy(cx + 0.4, yr + 0.3)
                self.cell(col_w[i] - 0.8, row_h - 0.6, self._t(val), align="C")
            yr += row_h

        self.set_y(yr + 1)

    # ── tax detail ─────────────────────────────────────────────
    def _draw_tax(self):
        tax = self.data["tax"]
        t = self.data["totals"]
        pw = self.w - self.l_margin - self.r_margin
        headers = [
            "Baza de\ncalcul", "Nr. crt TVA", "Motivul\nscutirii",
            "Codul\nmotivului",
        ]
        cw = [pw * r for r in [0.25, 0.20, 0.25, 0.30]]
        rows = [[
            f"{t['line_extension']:.2f}",
            f"{t['tax_amount']:.2f}",
            "",
            tax.get("exemption_reason_code", ""),
        ]]
        self._table("Detalierea TVA", headers, cw, rows)

    # ── line items ─────────────────────────────────────────────
    def _draw_lines(self):
        tax = self.data["tax"]
        pw = self.w - self.l_margin - self.r_margin

        headers = [
            "Nume articol /\nDescriere articol",
            "Linia",
            "Pret net al\narticolului",
            "Moneda",
            "Cantitate\nfacturata",
            "Valoare\nneta",
            "UM",
        ]
        cw = [pw * r for r in [0.34, 0.06, 0.13, 0.08, 0.10, 0.13, 0.06, 0.10]]
        cw = cw[:7]
        total_cw = sum(cw)
        cw[0] += pw - total_cw

        rows = []
        for item in self.data["line_items"]:
            rows.append([
                item["description"],
                str(item["id"]),
                f"{item['unit_price']:.6f}",
                self.data["currency"],
                f"{item['quantity']:.2f}",
                f"{item['line_total']:.2f}",
                item["unit_code"],
            ])
        self._table("Linii factura", headers, cw, rows, hdr_h=7, row_h=4.5)

    # ── payment ────────────────────────────────────────────────
    def _draw_payment(self):
        p = self.data["payment"]
        y = self.get_y()
        x = self.l_margin
        pw = self.w - self.l_margin - self.r_margin

        self.set_fill_color(*HDR_BG)
        self.set_text_color(*BLUE)
        self._f("B", 6.5)
        self.set_xy(x, y)
        self.cell(pw, 4.5, self._t("Instructiuni de plata"), fill=True)
        y += 4.5

        y = self._pair(x, y, pw, "Nota privind instrumentul de plata", p["means_code"])
        y = self._pair(x, y, pw, "Explicatii privind instrumentul de plata", "")
        y = self._pair(x, y, pw, "Nr. cont de plata", p["iban"])
        y = self._pair(x, y, pw, "Numele contului de plata", p["bank_name"])
        self.set_y(y + 1)

    # ── delivery ───────────────────────────────────────────────
    def _draw_delivery(self):
        d = self.data["delivery"]
        y = self.get_y()
        x = self.l_margin
        pw = self.w - self.l_margin - self.r_margin

        self.set_fill_color(*HDR_BG)
        self.set_text_color(*BLUE)
        self._f("B", 6.5)
        self.set_xy(x, y)
        self.cell(pw, 4.5, self._t("Informatii referitoare la livrare"), fill=True)
        y += 4.5

        y = self._put(x, y, pw, "Adresa livrare", "B", 6, BLUE)
        y = self._pair(x, y, pw, "Strada", d["street"])
        y = self._put(x, y, pw, d["city"], "", 6.5, DARK)
        y = self._vpair(x, y, pw, d["county"], "Regiune")
        y = self._vpair(x, y, pw, d["country_code"], "Tara")
        self.set_y(y)

    # ── footer ─────────────────────────────────────────────────
    def footer(self):
        self.set_y(-9)
        self.set_text_color(*GRAY)
        self._f("", 6)
        self.cell(0, 3, self._t(f"Pagina  {self.page_no()}    din    {{nb}}"), align="R")

    # ── build ──────────────────────────────────────────────────
    def build(self) -> bytes:
        self.alias_nb_pages()
        self.add_page()
        self._draw_header()
        self._draw_totals()
        self._draw_tax()
        self._draw_lines()
        self._draw_payment()
        self._draw_delivery()
        return self.output()


def generate_pdf(data: dict) -> bytes:
    pdf = EFacturaPDF(data)
    return bytes(pdf.build())
