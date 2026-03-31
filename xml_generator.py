from lxml import etree


NS_INV = "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
NS_CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
NS_CEC = "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"
NS_CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"

NSMAP = {
    None: NS_INV,
    "cac": NS_CAC,
    "cec": NS_CEC,
    "cbc": NS_CBC,
}

CUSTOMIZATION_ID = (
    "urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1"
)


def _cbc(parent, tag, text, **attribs):
    el = etree.SubElement(parent, f"{{{NS_CBC}}}{tag}", **attribs)
    el.text = str(text)
    return el


def _cac(parent, tag):
    return etree.SubElement(parent, f"{{{NS_CAC}}}{tag}")


def _build_address(parent, addr):
    postal = _cac(parent, "PostalAddress")
    _cbc(postal, "StreetName", addr["street"])
    _cbc(postal, "CityName", addr["city"])
    _cbc(postal, "CountrySubentity", addr["county"])
    country = _cac(postal, "Country")
    _cbc(country, "IdentificationCode", addr["country_code"])


def _build_party(parent, party_tag, data):
    wrapper = _cac(parent, party_tag)
    party = _cac(wrapper, "Party")

    party_name = _cac(party, "PartyName")
    _cbc(party_name, "Name", data["name"])

    _build_address(party, data)

    tax_scheme_wrapper = _cac(party, "PartyTaxScheme")
    _cbc(tax_scheme_wrapper, "CompanyID", data["tax_id"])
    _cac(tax_scheme_wrapper, "TaxScheme")

    legal = _cac(party, "PartyLegalEntity")
    _cbc(legal, "RegistrationName", data["name"])
    _cbc(legal, "CompanyID", data["registration_number"])


def generate_xml(data: dict) -> bytes:
    """Generate a UBL 2.1 e-Factura XML in CIUS-RO format."""

    inv = etree.Element(f"{{{NS_INV}}}Invoice", nsmap=NSMAP)

    _cbc(inv, "CustomizationID", CUSTOMIZATION_ID)
    _cbc(inv, "ID", data["invoice_number"])
    _cbc(inv, "IssueDate", data["issue_date"])
    _cbc(inv, "DueDate", data["due_date"])
    _cbc(inv, "InvoiceTypeCode", data["invoice_type_code"])
    _cbc(inv, "DocumentCurrencyCode", data["currency"])

    _build_party(inv, "AccountingSupplierParty", data["supplier"])
    _build_party(inv, "AccountingCustomerParty", data["customer"])

    delivery = _cac(inv, "Delivery")
    del_loc = _cac(delivery, "DeliveryLocation")
    del_addr = _cac(del_loc, "Address")
    _cbc(del_addr, "StreetName", data["delivery"]["street"])
    _cbc(del_addr, "CityName", data["delivery"]["city"])
    _cbc(del_addr, "CountrySubentity", data["delivery"]["county"])
    del_country = _cac(del_addr, "Country")
    _cbc(del_country, "IdentificationCode", data["delivery"]["country_code"])

    pm = _cac(inv, "PaymentMeans")
    _cbc(pm, "PaymentMeansCode", data["payment"]["means_code"])
    fin_acc = _cac(pm, "PayeeFinancialAccount")
    _cbc(fin_acc, "ID", data["payment"]["iban"])
    _cbc(fin_acc, "Name", data["payment"]["bank_name"])

    tax = data["tax"]
    totals = data["totals"]
    currency = data["currency"]

    tax_total = _cac(inv, "TaxTotal")
    _cbc(tax_total, "TaxAmount", f"{totals['tax_amount']:.2f}", currencyID=currency)
    tax_sub = _cac(tax_total, "TaxSubtotal")
    _cbc(tax_sub, "TaxableAmount", f"{totals['line_extension']:.2f}", currencyID=currency)
    _cbc(tax_sub, "TaxAmount", f"{totals['tax_amount']:.2f}", currencyID=currency)
    tax_cat = _cac(tax_sub, "TaxCategory")
    _cbc(tax_cat, "ID", tax["category_id"])
    _cbc(tax_cat, "Percent", f"{tax['percent']:.2f}")
    if tax.get("exemption_reason_code"):
        _cbc(tax_cat, "TaxExemptionReasonCode", tax["exemption_reason_code"])
    ts = _cac(tax_cat, "TaxScheme")
    _cbc(ts, "ID", "VAT")

    lmt = _cac(inv, "LegalMonetaryTotal")
    _cbc(lmt, "LineExtensionAmount", f"{totals['line_extension']:.2f}", currencyID=currency)
    _cbc(lmt, "TaxExclusiveAmount", f"{totals['tax_exclusive']:.2f}", currencyID=currency)
    _cbc(lmt, "TaxInclusiveAmount", f"{totals['tax_inclusive']:.2f}", currencyID=currency)
    _cbc(lmt, "PayableAmount", f"{totals['payable']:.2f}", currencyID=currency)

    for item in data["line_items"]:
        line = _cac(inv, "InvoiceLine")
        _cbc(line, "ID", str(item["id"]))
        _cbc(line, "InvoicedQuantity", f"{item['quantity']:.2f}", unitCode=item["unit_code"])
        _cbc(line, "LineExtensionAmount", f"{item['line_total']:.2f}", currencyID=currency)
        li_item = _cac(line, "Item")
        _cbc(li_item, "Name", item["description"])
        class_tax = _cac(li_item, "ClassifiedTaxCategory")
        _cbc(class_tax, "ID", tax["category_id"])
        ct_ts = _cac(class_tax, "TaxScheme")
        _cbc(ct_ts, "ID", "VAT")
        price = _cac(line, "Price")
        _cbc(price, "PriceAmount", f"{item['unit_price']:.6f}", currencyID=currency)

    xml_bytes = etree.tostring(inv, xml_declaration=True, encoding="UTF-8")
    return xml_bytes
