import streamlit as st
from datetime import date, timedelta
from xml_generator import generate_xml
from pdf_generator import generate_pdf

st.set_page_config(page_title="RO e-Factura Generator", page_icon="🧾", layout="wide")

UNIT_CODES = {
    "HUR": "Ore (HUR)",
    "C62": "Bucati (C62)",
    "DAY": "Zile (DAY)",
    "MON": "Luni (MON)",
    "KGM": "Kilograme (KGM)",
    "MTR": "Metri (MTR)",
    "LTR": "Litri (LTR)",
}

TAX_CATEGORIES = {
    "O": "O - Neimpozabil",
    "S": "S - Cota standard (19%)",
    "E": "E - Scutit",
    "Z": "Z - Cota zero",
    "AE": "AE - Taxare inversa",
    "K": "K - Livrare intracomunitara",
    "G": "G - Export",
}

EXEMPTION_CODES = {
    "O": "VATEX-EU-O",
    "E": "VATEX-EU-E",
    "AE": "VATEX-EU-AE",
    "K": "VATEX-EU-IC",
    "G": "VATEX-EU-G",
    "Z": "",
    "S": "",
}

PAYMENT_MEANS = {
    "42": "42 - Transfer bancar",
    "30": "30 - Credit transfer",
    "48": "48 - Card bancar",
    "49": "49 - Debit direct",
    "1": "1 - Nedefinit",
}


def init_session_state():
    if "line_items" not in st.session_state:
        st.session_state.line_items = [
            {"description": "Servicii de dezvoltare software.", "quantity": 160.0, "unit_code": "HUR", "unit_price": 214.0},
            {"description": "Refacturare deplasare client", "quantity": 1.0, "unit_code": "HUR", "unit_price": 2398.47},
        ]


def add_line_item():
    st.session_state.line_items.append(
        {"description": "", "quantity": 1.0, "unit_code": "HUR", "unit_price": 0.0}
    )


def remove_line_item(idx):
    if len(st.session_state.line_items) > 1:
        st.session_state.line_items.pop(idx)


def build_invoice_data(header, supplier, customer, delivery, payment, tax_cfg, items):
    line_items = []
    for i, item in enumerate(items):
        line_total = round(item["quantity"] * item["unit_price"], 2)
        line_items.append({
            "id": i + 1,
            "description": item["description"],
            "quantity": item["quantity"],
            "unit_code": item["unit_code"],
            "unit_price": item["unit_price"],
            "line_total": line_total,
        })

    line_extension = round(sum(li["line_total"] for li in line_items), 2)
    tax_amount = round(line_extension * tax_cfg["percent"] / 100, 2)
    tax_inclusive = round(line_extension + tax_amount, 2)

    return {
        "invoice_number": header["invoice_number"],
        "issue_date": header["issue_date"].strftime("%Y-%m-%d"),
        "due_date": header["due_date"].strftime("%Y-%m-%d"),
        "invoice_type_code": header["invoice_type_code"],
        "currency": header["currency"],
        "supplier": supplier,
        "customer": customer,
        "delivery": delivery,
        "payment": payment,
        "tax": {
            "category_id": tax_cfg["category_id"],
            "percent": tax_cfg["percent"],
            "exemption_reason_code": tax_cfg["exemption_reason_code"],
        },
        "line_items": line_items,
        "totals": {
            "line_extension": line_extension,
            "tax_exclusive": line_extension,
            "tax_amount": tax_amount,
            "tax_inclusive": tax_inclusive,
            "payable": tax_inclusive,
        },
    }


def main():
    init_session_state()

    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.5rem; }
        div[data-testid="stExpander"] details { border: 1px solid #29417a22; border-radius: 8px; }
        div[data-testid="stExpander"] summary p { font-weight: 600; color: #29417a; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("RO e-Factura Generator")
    st.caption("Genereaza facturi electronice in format UBL 2.1 (CIUS-RO) — PDF si XML")

    # ── Invoice Header ──────────────────────────────────────────────
    with st.expander("Detalii factura", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        inv_number = c1.text_input("Nr. factura", value="SP19")
        issue_date = c2.date_input("Data emitere", value=date(2026, 3, 2))
        due_date = c3.date_input("Data scadenta", value=date(2026, 4, 17))
        currency = c4.selectbox("Moneda", ["RON", "EUR", "USD"], index=0)
        inv_type = c1.selectbox("Codul tipului facturii", ["380", "381", "384", "389"],
                                index=0,
                                help="380=Factura, 381=Nota de credit, 384=Factura corectata")

    header = {
        "invoice_number": inv_number,
        "issue_date": issue_date,
        "due_date": due_date,
        "currency": currency,
        "invoice_type_code": inv_type,
    }

    # ── Supplier & Customer side by side ────────────────────────────
    col_sup, col_cust = st.columns(2)

    with col_sup:
        with st.expander("VANZATOR (Furnizor)", expanded=True):
            s_name = st.text_input("Denumire firma", value="ECHOTECH SOLUTIONS S.R.L.", key="s_name")
            sc1, sc2 = st.columns(2)
            s_cui = sc1.text_input("CUI", value="49196954", key="s_cui")
            s_reg = sc2.text_input("Nr. inregistrare (J)", value="J02/1838/2023", key="s_reg")
            s_street = st.text_input("Strada", value="STR. ARENEI, NR.57", key="s_street")
            sc3, sc4 = st.columns(2)
            s_city = sc3.text_input("Oras", value="VARFURILE", key="s_city")
            s_county = sc4.text_input("Judet (RO-XX)", value="RO-AR", key="s_county")
            s_country = st.text_input("Cod tara", value="RO", key="s_country")

    supplier = {
        "name": s_name, "tax_id": s_cui, "registration_number": s_reg,
        "street": s_street, "city": s_city, "county": s_county, "country_code": s_country,
    }

    with col_cust:
        with st.expander("CUMPARATOR (Client)", expanded=True):
            c_name = st.text_input("Denumire firma", value="REBELDOT SOLUTIONS S.R.L.", key="c_name")
            cc1, cc2 = st.columns(2)
            c_cui = cc1.text_input("CUI", value="39271439", key="c_cui")
            c_reg = cc2.text_input("Nr. inregistrare (J)", value="J12/1724/2018", key="c_reg")
            c_street = st.text_input("Strada", value="SAT SALICEA, G SALICEA, NR. 104F", key="c_street")
            cc3, cc4 = st.columns(2)
            c_city = cc3.text_input("Oras", value="CIURILA", key="c_city")
            c_county = cc4.text_input("Judet (RO-XX)", value="RO-CJ", key="c_county")
            c_country = st.text_input("Cod tara", value="RO", key="c_country")

    customer = {
        "name": c_name, "tax_id": c_cui, "registration_number": c_reg,
        "street": c_street, "city": c_city, "county": c_county, "country_code": c_country,
    }

    # ── Delivery & Payment ──────────────────────────────────────────
    col_del, col_pay = st.columns(2)

    with col_del:
        with st.expander("Adresa de livrare", expanded=False):
            same_as_customer = st.checkbox("Aceeasi cu adresa clientului", value=True)
            if same_as_customer:
                delivery = {
                    "street": c_street, "city": c_city,
                    "county": c_county, "country_code": c_country,
                }
            else:
                d_street = st.text_input("Strada", key="d_street")
                dc1, dc2 = st.columns(2)
                d_city = dc1.text_input("Oras", key="d_city")
                d_county = dc2.text_input("Judet (RO-XX)", key="d_county")
                d_country = st.text_input("Cod tara", value="RO", key="d_country")
                delivery = {
                    "street": d_street, "city": d_city,
                    "county": d_county, "country_code": d_country,
                }

    with col_pay:
        with st.expander("Instructiuni de plata", expanded=False):
            means_options = list(PAYMENT_MEANS.keys())
            means_labels = list(PAYMENT_MEANS.values())
            p_means = st.selectbox("Modalitate de plata", means_options,
                                   format_func=lambda x: PAYMENT_MEANS[x], index=0)
            p_iban = st.text_input("IBAN", value="RO78BTRLRONCRT0CP6394401")
            p_bank = st.text_input("Banca", value="Banca Transilvania")

    payment = {"means_code": p_means, "iban": p_iban, "bank_name": p_bank}

    # ── Tax Configuration ───────────────────────────────────────────
    with st.expander("Configurare TVA", expanded=False):
        tc1, tc2, tc3 = st.columns(3)
        cat_options = list(TAX_CATEGORIES.keys())
        tax_cat = tc1.selectbox("Categoria TVA", cat_options,
                                format_func=lambda x: TAX_CATEGORIES[x], index=0)
        default_pct = 19.0 if tax_cat == "S" else 0.0
        tax_pct = tc2.number_input("Procent TVA (%)", min_value=0.0, max_value=100.0,
                                   value=default_pct, step=0.5)
        default_exempt = EXEMPTION_CODES.get(tax_cat, "")
        tax_exempt = tc3.text_input("Cod motiv scutire", value=default_exempt)

    tax_cfg = {
        "category_id": tax_cat,
        "percent": tax_pct,
        "exemption_reason_code": tax_exempt,
    }

    # ── Line Items ──────────────────────────────────────────────────
    st.subheader("Linii factura")

    total_net = 0.0
    items_valid = True

    for i, item in enumerate(st.session_state.line_items):
        with st.container():
            cols = st.columns([0.4, 1.5, 0.5, 0.5, 0.6, 0.5, 0.3])
            cols[0].markdown(f"**#{i + 1}**")

            item["description"] = cols[1].text_input(
                "Descriere", value=item["description"], key=f"desc_{i}",
                label_visibility="collapsed", placeholder="Descriere articol"
            )
            item["quantity"] = cols[2].number_input(
                "Cantitate", value=item["quantity"], min_value=0.0,
                step=1.0, key=f"qty_{i}", label_visibility="collapsed",
            )

            unit_keys = list(UNIT_CODES.keys())
            current_idx = unit_keys.index(item["unit_code"]) if item["unit_code"] in unit_keys else 0
            item["unit_code"] = cols[3].selectbox(
                "UM", unit_keys, index=current_idx, key=f"unit_{i}",
                label_visibility="collapsed",
                format_func=lambda x: UNIT_CODES.get(x, x),
            )

            item["unit_price"] = cols[4].number_input(
                "Pret unitar", value=item["unit_price"], min_value=0.0,
                step=0.01, key=f"price_{i}", label_visibility="collapsed",
                format="%.2f",
            )

            line_total = round(item["quantity"] * item["unit_price"], 2)
            cols[5].metric("Total", f"{line_total:.2f}")
            total_net += line_total

            if len(st.session_state.line_items) > 1:
                cols[6].button("✕", key=f"del_{i}", on_click=remove_line_item, args=(i,))

            if not item["description"].strip():
                items_valid = False

    hdr_cols = st.columns([0.4, 1.5, 0.5, 0.5, 0.6, 0.5, 0.3])
    hdr_cols[0].write("")
    hdr_cols[1].write("**Descriere**")
    hdr_cols[2].write("**Cant.**")
    hdr_cols[3].write("**UM**")
    hdr_cols[4].write("**Pret**")
    hdr_cols[5].write("**Total**")

    bc1, bc2, _ = st.columns([1, 1, 4])
    bc1.button("+ Adauga linie", on_click=add_line_item, use_container_width=True)

    # ── Totals Preview ──────────────────────────────────────────────
    st.divider()
    tax_amount = round(total_net * tax_pct / 100, 2)
    total_with_tax = round(total_net + tax_amount, 2)

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("Total Net", f"{total_net:.2f} {currency}")
    mc2.metric("TVA ({:.0f}%)".format(tax_pct), f"{tax_amount:.2f} {currency}")
    mc3.metric("Total cu TVA", f"{total_with_tax:.2f} {currency}")
    mc4.metric("Total de plata", f"{total_with_tax:.2f} {currency}")

    # ── Generate Buttons ────────────────────────────────────────────
    st.divider()

    can_generate = items_valid and inv_number.strip() and s_name.strip() and c_name.strip()

    if not can_generate:
        st.warning("Completati cel putin: Nr. factura, Denumire furnizor, Denumire client si descrierea articolelor.")

    g1, g2, _ = st.columns([1, 1, 4])

    if g1.button("Genereaza PDF", type="primary", disabled=not can_generate,
                  use_container_width=True):
        data = build_invoice_data(header, supplier, customer, delivery, payment, tax_cfg,
                                  st.session_state.line_items)
        pdf_bytes = generate_pdf(data)
        st.session_state["pdf_bytes"] = pdf_bytes
        st.session_state["pdf_filename"] = f"{inv_number}.pdf"

    if g2.button("Genereaza XML", type="secondary", disabled=not can_generate,
                 use_container_width=True):
        data = build_invoice_data(header, supplier, customer, delivery, payment, tax_cfg,
                                  st.session_state.line_items)
        xml_bytes = generate_xml(data)
        st.session_state["xml_bytes"] = xml_bytes
        st.session_state["xml_filename"] = f"{inv_number}.xml"

    # ── Download Buttons ────────────────────────────────────────────
    dl1, dl2, _ = st.columns([1, 1, 4])

    if "pdf_bytes" in st.session_state:
        dl1.download_button(
            "Descarca PDF",
            data=st.session_state["pdf_bytes"],
            file_name=st.session_state["pdf_filename"],
            mime="application/pdf",
            use_container_width=True,
        )

    if "xml_bytes" in st.session_state:
        dl2.download_button(
            "Descarca XML",
            data=st.session_state["xml_bytes"],
            file_name=st.session_state["xml_filename"],
            mime="application/xml",
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
