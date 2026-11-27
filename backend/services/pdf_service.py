try:
    import qrcode
    from fpdf import FPDF
    QR_FPDF_OK = True
except ImportError:
    QR_FPDF_OK = False

import io
import tempfile
import os
from datetime import datetime, timedelta

# Dimensions étiquette 4 × 6 pouces (mm)
W = 101.6
H = 152.4
M = 5      # marge latérale


class PDFService:
    @staticmethod
    def generate_delivery_label(order, store, items, total_weight_lb: float = 0.0, mission_id: str = None, tracking_code: str = None):
        """Génère un bon de livraison 4x6 pouces sans table produit ni signature."""
        if not QR_FPDF_OK:
            raise Exception("Les librairies PDF/QR Code ne sont pas installées.")

        pdf = FPDF(unit="mm", format=(W, H))
        pdf.set_auto_page_break(auto=False)
        pdf.add_page()

        # ── QR Code (généré en premier pour le placer en haut à droite) ───────
        if mission_id:
            qr_data = f"IC_MISSION:{mission_id}"
        else:
            qr_data = f"ORDER:{order.order_number}|ID:{order.id}"

        qr = qrcode.QRCode(version=1, box_size=8, border=2)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img_qr = qr.make_image(fill_color="black", back_color="white")
        from PIL import Image as PILImage
        buf = io.BytesIO()
        img_qr.save(buf, format='PNG')
        buf.seek(0)
        pil_rgb = PILImage.open(buf).convert('RGB')
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = tmp.name
        pil_rgb.save(tmp_path, format='PNG')

        QR_SIZE = 26
        QR_X    = W - M - QR_SIZE
        QR_Y    = 13

        # ── Header sombre ─────────────────────────────────────────────────────
        pdf.set_fill_color(26, 35, 126)     # bleu foncé
        pdf.rect(0, 0, W, 12, 'F')

        pdf.set_font("helvetica", 'B', 9)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(M, 2)
        pdf.cell(W - M * 2 - QR_SIZE, 8, txt="BON DE LIVRAISON", ln=False)

        pdf.set_font("helvetica", '', 7.5)
        pdf.set_xy(M, 2)
        # Numéro de commande à droite du texte, avant le QR
        pdf.cell(W - M * 2, 8, txt=f"#{order.order_number}", align='R', ln=False)
        pdf.set_text_color(0, 0, 0)

        # QR code
        try:
            pdf.image(tmp_path, x=QR_X, y=QR_Y, w=QR_SIZE)
        finally:
            os.unlink(tmp_path)

        # Code de saisie manuelle — sera affiché en bas de l'étiquette (après tout le contenu)
        if tracking_code:
            manual_code = tracking_code
        elif mission_id:
            manual_code = mission_id[:12].upper()
        else:
            manual_code = order.order_number

        # ── Expediteur ────────────────────────────────────────────────────────
        y = 13
        W_BLOCK = QR_X - M - 2   # largeur bloc texte (à gauche du QR)

        pdf.set_font("helvetica", 'B', 6.5)
        pdf.set_fill_color(240, 240, 240)
        pdf.set_xy(M, y)
        pdf.cell(W_BLOCK, 5, txt=" EXPEDITEUR", border=1, fill=True)
        pdf.set_font("helvetica", '', 7.5)
        y += 5
        for line in [
            store.name or "-",
            store.address or "Adresse boutique",
            f"{store.city or ''} - Haiti".strip(" -"),
            f"Tel: {store.phone or 'N/A'}",
        ]:
            pdf.set_xy(M, y)
            pdf.cell(W_BLOCK, 5, txt=f" {line}", border='LR')
            y += 5
        pdf.set_xy(M, y)
        pdf.cell(W_BLOCK, 0, border='T')

        # ── Destinataire ──────────────────────────────────────────────────────
        y = QR_Y + QR_SIZE + 2   # juste sous le QR code

        pdf.set_font("helvetica", 'B', 6.5)
        pdf.set_fill_color(26, 35, 126)
        pdf.set_text_color(255, 255, 255)
        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 5, txt=" DESTINATAIRE", border=0, fill=True)
        pdf.set_text_color(0, 0, 0)
        y += 5

        ship = order.shipping_address or {}
        dest_name  = ship.get('name', ship.get('first_name', 'Client'))
        dest_addr  = ship.get('address', 'N/A')
        dest_city  = ship.get('city', '')
        dest_phone = ship.get('phone', 'N/A')

        pdf.set_font("helvetica", 'B', 8)
        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 5.5, txt=f" {dest_name}", border='LR')
        y += 5.5

        pdf.set_font("helvetica", '', 7.5)
        for line in [dest_addr, f"{dest_city} - Haiti", f"Tel: {dest_phone}"]:
            if not line.strip(" -"):
                continue
            pdf.set_xy(M, y)
            pdf.cell(W - M * 2, 5, txt=f" {line}", border='LR')
            y += 5
        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 0, border='T')
        y += 3

        # ── Bande logistique ──────────────────────────────────────────────────
        pdf.set_fill_color(245, 245, 245)
        pdf.set_font("helvetica", 'B', 6.5)
        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 5, txt=" DETAILS LIVRAISON", border=1, fill=True)
        y += 5

        mode = getattr(items[0], 'delivery_mode', 'TRANSPORT') if items else 'TRANSPORT'
        date_cmd = order.created_at.strftime("%d/%m/%Y")
        try:
            days = int((order.shipping_info or {}).get('delivery_days', 5))
            expected = (order.created_at + timedelta(days=days)).strftime("%d/%m/%Y")
        except Exception:
            expected = "N/A"

        weight_kg  = total_weight_lb * 0.453592
        weight_str = f"{total_weight_lb:.2f} lb ({weight_kg:.2f} kg)" if total_weight_lb > 0 else "N/A"
        payment_lbl = "A la livraison (COD)" if getattr(order, 'payment_method', '') == 'cash_on_delivery' else "Deja paye"

        half = (W - M * 2) / 2
        logistic_rows = [
            ("Date commande:", date_cmd,  "Mode:", mode),
            ("Livraison prev.:", expected, "Poids:", weight_str),
            ("Paiement:", payment_lbl,    "", ""),
        ]
        pdf.set_font("helvetica", '', 6.5)
        for lbl1, val1, lbl2, val2 in logistic_rows:
            pdf.set_xy(M, y)
            pdf.set_font("helvetica", 'B', 6.5)
            pdf.cell(18, 5, txt=lbl1, border='L')
            pdf.set_font("helvetica", '', 6.5)
            pdf.cell(half - 18, 5, txt=val1, border='R')
            if lbl2:
                pdf.set_font("helvetica", 'B', 6.5)
                pdf.cell(18, 5, txt=lbl2, border=0)
                pdf.set_font("helvetica", '', 6.5)
                pdf.cell(half - 18, 5, txt=val2, border='R')
            else:
                pdf.cell(half, 5, txt="", border='R')
            y += 5

        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 0, border='T')
        y += 3

        # ── Articles (liste compacte, sans table) ─────────────────────────────
        pdf.set_font("helvetica", 'B', 6.5)
        pdf.set_fill_color(245, 245, 245)
        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 5, txt=" ARTICLES", border=1, fill=True)
        y += 5

        subtotal     = 0.0
        shipping_cost = 0.0
        try:
            si = order.shipping_info or {}
            shipping_cost = float(si.get('price', 0) or 0)
        except Exception:
            shipping_cost = 0.0

        pdf.set_font("helvetica", '', 7.5)
        for item in items:
            title = item.product_title or "Article"
            max_chars = 32
            if len(title) > max_chars:
                title = title[:max_chars - 1] + "."
            line_total = item.unit_price * item.quantity
            subtotal  += line_total

            pdf.set_xy(M, y)
            # Nom article à gauche, quantité + prix à droite
            pdf.cell(W - M * 2 - 28, 5.5, txt=f" {title}", border='LR')
            pdf.cell(12, 5.5, txt=f"x{item.quantity}", border='R', align='C')
            pdf.cell(16, 5.5, txt=f"{line_total:.0f} G", border='R', align='R')
            y += 5.5

        pdf.set_xy(M, y)
        pdf.cell(W - M * 2, 0, border='T')
        y += 2

        # ── Totaux ────────────────────────────────────────────────────────────
        pdf.set_font("helvetica", '', 7.5)
        tw = W - M * 2
        col_lbl = tw - 22

        pdf.set_xy(M, y)
        pdf.cell(col_lbl, 5, txt="Sous-total produits", border=0, align='R')
        pdf.cell(22, 5, txt=f"{subtotal:.2f} HTG", border=0, align='R')
        y += 5

        if shipping_cost > 0:
            pdf.set_xy(M, y)
            pdf.cell(col_lbl, 5, txt="Frais de livraison", border=0, align='R')
            pdf.cell(22, 5, txt=f"{shipping_cost:.2f} HTG", border=0, align='R')
            y += 5

        grand_total = subtotal + shipping_cost
        pdf.set_fill_color(26, 35, 126)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("helvetica", 'B', 8.5)
        pdf.set_xy(M, y)
        pdf.cell(col_lbl, 7, txt="TOTAL", border=0, fill=True, align='R')
        pdf.cell(22, 7, txt=f"{grand_total:.2f} HTG", border=0, fill=True, align='R')
        pdf.set_text_color(0, 0, 0)
        y += 9

        # ── Notes ─────────────────────────────────────────────────────────────
        if order.notes and y < H - 14:
            pdf.set_font("helvetica", 'I', 6.5)
            pdf.set_xy(M, y)
            pdf.multi_cell(W - M * 2, 4, txt=f"Note: {order.notes}")
            y = pdf.get_y() + 2

        # ── Code de saisie manuelle ────────────────────────────────────────────
        # Placé juste avant le footer — toujours visible, jamais écrasé
        pdf.set_y(H - 22)
        pdf.set_fill_color(248, 249, 255)
        pdf.set_draw_color(180, 180, 220)
        pdf.set_xy(M, H - 23)
        pdf.cell(W - M * 2, 14, border=1, fill=True)   # cadre en pointillé visuel

        pdf.set_font("helvetica", '', 5.5)
        pdf.set_text_color(100, 100, 130)
        pdf.set_xy(M, H - 22.5)
        pdf.cell(W - M * 2, 4, txt="Si le QR code ne fonctionne pas, tapez ce code dans l'application :", align='C')

        pdf.set_font("helvetica", 'B', 11)
        pdf.set_text_color(26, 35, 126)
        pdf.set_xy(M, H - 18)
        pdf.cell(W - M * 2, 8, txt=manual_code, align='C')

        pdf.set_draw_color(0, 0, 0)   # reset

        # ── Footer ────────────────────────────────────────────────────────────
        pdf.set_y(H - 7)
        pdf.set_font("helvetica", '', 5.5)
        pdf.set_text_color(150, 150, 150)
        pdf.cell(0, 5,
            txt=f"Genere le {datetime.now().strftime('%d/%m/%Y %H:%M')} - Infinity Cycle",
            align='C')

        return pdf.output()
