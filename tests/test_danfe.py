"""
DANFE in the NT 2026.010 layout. Most fixtures were issued before 2026-12-01,
when DanfeLayout.AUTO still picks the MOC 7.0 layout, so these tests force
the new one.
"""

import re
import warnings
from dataclasses import replace

import pytest

from brazilfiscalreport.danfe import (
    Danfe,
    DanfeConfig,
    DanfeLayout,
    DecimalConfig,
    FontSize,
    FontType,
    FooterStamp,
    InvoiceDisplay,
    Margins,
    ProductDescriptionConfig,
    ReceiptPosition,
    TaxConfiguration,
)
from brazilfiscalreport.danfe.danfe import resolve_layout
from brazilfiscalreport.danfe.danfe_conf import PRODUCT_DESCRIPTION_MIN_WIDTH
from brazilfiscalreport.danfe.danfe_moc_7_0 import DanfeMoc70
from brazilfiscalreport.danfe.danfe_nt_2026_010 import DanfeNt2026010
from brazilfiscalreport.danfe.models import LabeledValue
from tests.conftest import assert_pdf_equal, get_pdf_output_path


def plain_spaces(text):
    """
    The short fields of the item description have non-breaking spaces, which
    keep them whole when it is wrapped and are printed as plain spaces.
    """
    return text.replace("\u00a0", " ")


@pytest.fixture
def load_danfe(load_xml):
    def _load_danfe(filename, config=None):
        xml_content = load_xml(f"danfe/{filename}")
        config = replace(config or DanfeConfig(), layout=DanfeLayout.NT_2026_010)
        return Danfe(xml=xml_content, config=config)

    return _load_danfe


@pytest.fixture(scope="module")
def default_danfe_config(logo_path):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        logo=logo_path,
        receipt_pos=ReceiptPosition.TOP,
    )
    return config


def test_danfe_default(tmp_path, load_danfe):
    danfe = load_danfe("nfe_test_1.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_default")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_sn(tmp_path, load_danfe):
    """
    Tests the creation of a DANFE for an Electronic Invoice (NF-e) issued by a company
    opting for the Simples Nacional regime.
    """
    danfe = load_danfe("nfe_test_sn.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_sn")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_minimal(tmp_path, load_danfe):
    minimal_config = DanfeConfig(
        margins=Margins(top=8, right=8, bottom=8, left=8),
        decimal_config=DecimalConfig(price_precision=2, quantity_precision=2),
    )
    danfe = load_danfe("nfe_test_1.xml", config=minimal_config)
    pdf_path = get_pdf_output_path("danfe", "danfe_minimal")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_multi_page_products_lp(tmp_path, load_danfe, default_danfe_config):
    """
    Tests the creation of a DANFE with more than one page of products in landscape mode.
    """
    danfe = load_danfe(
        "nfe_multi_page_products_landscape.xml", config=default_danfe_config
    )
    pdf_path = get_pdf_output_path("danfe", "danfe_multipage_landscape")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_add_info_below_prod(tmp_path, load_danfe, default_danfe_config):
    """
    Tests the creation of a DANFE where the additional information exceeds the standard
    limit and the continuation is placed below the product table.
    This checks the layout adjustments needed when additional data overflows its usual
    space in the document.
    """
    danfe = load_danfe(
        "nfe_additional_info_continuation_in_product_table.xml",
        config=default_danfe_config,
    )
    pdf_path = get_pdf_output_path("danfe", "danfe_add_info_below_prod")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_add_info_below_prod_multipage(tmp_path, load_danfe):
    """
    When products span multiple pages and infCpl overflows the first page's
    additional data box, the continuation must use the free space below the
    product table on the last product page instead of creating an extra page.
    """
    config = DanfeConfig(
        decimal_config=DecimalConfig(
            price_precision=3,
            quantity_precision=2,
        ),
        product_description_config=ProductDescriptionConfig(
            display_branch=True,
            display_anp=True,
            display_anvisa=True,
        ),
        font_size=FontSize.SMALL,
        infcpl_semicolon_newline=True,
    )
    danfe = load_danfe(
        "nfe_additional_info_continuation_multipage_products.xml", config=config
    )
    assert danfe.page_no() == 2
    pdf_path = get_pdf_output_path("danfe", "danfe_add_info_below_prod_multipage")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_add_info_next_page(tmp_path, load_danfe, default_danfe_config):
    """
    Tests the creation of a DANFE where additional information exceeds the available
    space and overflows to the next page. This test ensures that the layout properly
    adjusts to accommodate additional data on a new page when it overflows beyond the
    first page's capacity.
    """
    danfe = load_danfe(
        "nfe_additional_info_continuation_in_next_page.xml", config=default_danfe_config
    )
    pdf_path = get_pdf_output_path("danfe", "danfe_add_info_next_page")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_overload(tmp_path, load_danfe, default_danfe_config, logo_path):
    overload_config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        logo=logo_path,
        receipt_pos=ReceiptPosition.BOTTOM,
        decimal_config=DecimalConfig(price_precision=6, quantity_precision=6),
        tax_configuration=TaxConfiguration.ICMS_ST,
        invoice_display=InvoiceDisplay.FULL_DETAILS,
        font_type=FontType.COURIER,
    )
    danfe = load_danfe("nfe_overload.xml", config=overload_config)
    pdf_path = get_pdf_output_path("danfe", "danfe_overload")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_duplicatas_only(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        invoice_display=InvoiceDisplay.DUPLICATES_ONLY,
    )
    danfe = load_danfe("nfe_overload.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_duplicatas_only")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_pis_config(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        display_pis_cofins=True,
    )
    danfe = load_danfe("nfe_test_1.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_pis_confins")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_product_description_with_branch(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_branch=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_test_branch.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_branch")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_product_description_with_branch_prefix(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_branch=True, branch_info_prefix="=>"
        ),
    )
    danfe = load_danfe("nfe_test_branch.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_branch_with_prefix")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_product_description_with_anp(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anp=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_test_anp.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_anp")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_product_description_with_anvisa(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_test_anvisa.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_anvisa")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_product_description_with_xped(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(display_xped=True),
    )
    danfe = load_danfe("nfe_xped.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_xped")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


@pytest.mark.parametrize(
    "display_xped, n_item_ped, line",
    [
        (True, "<nItemPed>10</nItemPed>", "Pedido: 4500012345 Item: 10"),
        (True, "", "Pedido: 4500012345"),
        (False, "<nItemPed>10</nItemPed>", None),
    ],
)
def test_danfe_xped_in_description(load_xml, display_xped, n_item_ped, line):
    """The purchase order (xPed and nItemPed) is printed only when enabled."""
    xml = load_xml("danfe/nfe_xped.xml").replace("<nItemPed>10</nItemPed>", n_item_ped)
    config = DanfeConfig(
        product_description_config=ProductDescriptionConfig(display_xped=display_xped),
        layout=DanfeLayout.NT_2026_010,
    )
    description = plain_spaces(Danfe(xml=xml, config=config).products[0].description)
    if line:
        assert description.endswith(f" {line}")
    else:
        assert "Pedido:" not in description


def test_danfe_with_production_environment(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        watermark_cancelled=True,
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_with_production_environment.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_with_production_environment")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_without_production_environment(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        watermark_cancelled=True,
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_without_production_environment.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_without_production_environment")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_default_production(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
        ),
    )
    danfe = load_danfe("nfe_with_production_environment.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_default_production")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_reforma_tributaria(tmp_path, load_danfe):
    danfe = load_danfe("nfe_reforma_tributaria.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_reforma_tributaria")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_rtc(tmp_path, load_danfe):
    """
    Layout of NT 2026.010: CRT in the header, IBS/CBS/IS totals, optional
    FCP/DIFAL and single-phase totals, ISSQN, item taxes (regular and
    effective rates, IS, IPI, single-phase, exempt and service items) and QR
    Code.
    """
    danfe = load_danfe("nfe_rtc.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_rtc")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_rtc_landscape(tmp_path, load_xml):
    xml = load_xml("danfe/nfe_rtc.xml").replace("<tpImp>1</tpImp>", "<tpImp>2</tpImp>")
    danfe = Danfe(xml=xml)
    pdf_path = get_pdf_output_path("danfe", "danfe_rtc_landscape")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


@pytest.mark.parametrize(
    "tp_imp, orientation",
    [
        ("0", "P"),
        ("1", "P"),
        ("2", "L"),
        ("3", "P"),
        ("4", "P"),
        ("5", "P"),
        ("6", "P"),
    ],
)
def test_danfe_orientation_by_tp_imp(load_xml, tp_imp, orientation):
    """
    Only tpImp=2 is the landscape DANFE; the other formats, including the
    DANFE Simplificado Tipo 2 (tpImp=6), print the regular DANFE in portrait.
    """
    xml = load_xml("danfe/nfe_rtc.xml").replace(
        "<tpImp>1</tpImp>", f"<tpImp>{tp_imp}</tpImp>"
    )
    assert Danfe(xml=xml).orientation == orientation


@pytest.mark.parametrize(
    "issue_date, layout",
    [
        ("<dhEmi>2026-11-30T23:59:59-03:00</dhEmi>", DanfeLayout.MOC_7_0),
        ("<dhEmi>2026-12-01T00:00:00-03:00</dhEmi>", DanfeLayout.NT_2026_010),
        # still 2026-11-30 in Brasília
        ("<dhEmi>2026-12-01T02:59:59+00:00</dhEmi>", DanfeLayout.MOC_7_0),
        # without UTC offset, Brasília time
        ("<dhEmi>2026-12-01T00:00:00</dhEmi>", DanfeLayout.NT_2026_010),
        # dEmi of the layouts before 3.10
        ("<dEmi>2026-11-30</dEmi>", DanfeLayout.MOC_7_0),
    ],
)
def test_danfe_layout_by_issue_date(load_xml, issue_date, layout):
    xml = load_xml("danfe/nfe_rtc.xml").replace(
        "<dhEmi>2026-12-01T10:00:00-03:00</dhEmi>", issue_date
    )
    assert resolve_layout(xml) == layout


def test_danfe_auto_layout(load_xml):
    assert isinstance(Danfe(xml=load_xml("danfe/nfe_test_1.xml")), DanfeMoc70)
    assert isinstance(Danfe(xml=load_xml("danfe/nfe_rtc.xml")), DanfeNt2026010)


def test_danfe_forced_layout(load_xml):
    """
    NT_2026_010 prints the new layout before 2026-12-01, for testing;
    MOC_7_0 keeps the old one and warns that it will be removed.
    """
    config = DanfeConfig(layout=DanfeLayout.NT_2026_010)
    danfe = Danfe(xml=load_xml("danfe/nfe_test_1.xml"), config=config)
    assert isinstance(danfe, DanfeNt2026010)

    config = DanfeConfig(layout=DanfeLayout.MOC_7_0)
    with pytest.warns(DeprecationWarning, match="MOC 7.0"):
        danfe = Danfe(xml=load_xml("danfe/nfe_rtc.xml"), config=config)
    assert isinstance(danfe, DanfeMoc70)


def test_danfe_rtc_big_font_size(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        font_size=FontSize.BIG,
    )
    danfe = load_danfe("nfe_rtc.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_rtc_big_font_size")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_rtc_item_taxes(load_danfe):
    products = load_danfe("nfe_rtc.xml").products

    # regular rates
    assert products[0].tax_bases == [
        LabeledValue("ICMS", "250,00"),
        LabeledValue("IBS / CBS", "250,00"),
        LabeledValue("IPI", "250,00"),
    ]
    assert products[0].tax_rates == (
        [
            LabeledValue("ICMS", "12,00%"),
            LabeledValue("IBS UF", "0,10%"),
            LabeledValue("IBS MUN", "0,00%"),
        ],
        [LabeledValue("CBS", "0,90%"), LabeledValue("IPI", "5,00%")],
    )
    # with gRed the effective rate (pAliqEfet) is printed
    assert products[1].tax_rates == (
        [
            LabeledValue("ICMS", "12,00%"),
            LabeledValue("IBS UF", "0,04%"),
            LabeledValue("IBS MUN", "0,00%"),
        ],
        [LabeledValue("CBS", "0,36%"), LabeledValue("IS", "10,00%")],
    )
    assert products[1].tax_values == (
        [
            LabeledValue("ICMS", "38,40"),
            LabeledValue("IBS UF", "0,21"),
            LabeledValue("IBS MUN", "0,00"),
        ],
        [LabeledValue("CBS", "1,90"), LabeledValue("IS", "48,00")],
    )
    # single-phase IBS/CBS, ad rem: the base is a quantity and the rate an
    # amount per unit, with no "%"; its single-phase ICMS has nothing to print
    assert products[2].tax_bases == [LabeledValue("IBS / CBS", "500,0000")]
    assert products[2].tax_rates == (
        [LabeledValue("IBS", "0,005")],
        [LabeledValue("CBS", "0,045")],
    )
    assert products[2].tax_values == (
        [LabeledValue("IBS", "2,50")],
        [LabeledValue("CBS", "22,50")],
    )
    # exempt item: nothing to print
    assert products[3].tax_bases == []
    assert products[3].tax_rates == ([], [])
    assert products[3].tax_values == ([], [])
    assert plain_spaces(products[3].fiscal_ids) == "[NCM 49019900] [cClassTrib 410001]"
    # service item: no ICMS group, so no CST
    assert products[4].cst_cfop == [LabeledValue("CFOP", "6933")]


def test_danfe_rtc_2027(tmp_path, load_xml):
    """
    NF-e issued in 2027 with the cases of version 1.10 of NT 2026.010:
    single-phase IBS/CBS (ad rem with withholding, withheld before and ad
    valorem), IS with percentage and specific rates, and vNFTot as the total
    of the note.
    """
    danfe = Danfe(xml=load_xml("danfe/nfe_rtc_2027.xml"))
    pdf_path = get_pdf_output_path("danfe", "danfe_rtc_2027")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_rtc_2027_item_taxes(load_xml):
    products = Danfe(xml=load_xml("danfe/nfe_rtc_2027.xml")).products
    regular, ad_rem, withheld, ad_valorem, is_both_rates, is_specific = products

    assert regular.tax_rates == (
        [
            LabeledValue("ICMS", "12,00%"),
            LabeledValue("IBS UF", "0,05%"),
            LabeledValue("IBS MUN", "0,05%"),
        ],
        [LabeledValue("CBS", "8,80%")],
    )

    # Single-phase IBS/CBS, ad rem: the base is a quantity and the rate an
    # amount per unit, with no "%". The tax subject to withholding
    # (gMonoReten) has its own lines, and IBS and CBS share the line of the
    # base when it is the same.
    assert ad_rem.tax_bases == [
        LabeledValue("IBS / CBS", "500,0000"),
        LabeledValue("IBS / CBS RETEN", "500,0000"),
    ]
    assert ad_rem.tax_rates == (
        [LabeledValue("IBS", "0,005"), LabeledValue("IBS RETEN", "0,001")],
        [LabeledValue("CBS", "0,045"), LabeledValue("CBS RETEN", "0,009")],
    )
    assert ad_rem.tax_values == (
        [LabeledValue("IBS", "2,50"), LabeledValue("IBS RETEN", "0,50")],
        [LabeledValue("CBS", "22,50"), LabeledValue("CBS RETEN", "4,50")],
    )

    # tax withheld before (gMonoRet): only the value, no base or rate
    assert withheld.tax_bases == []
    assert withheld.tax_rates == ([], [])
    assert withheld.tax_values == (
        [LabeledValue("IBS RETIDO", "1,20")],
        [LabeledValue("CBS RETIDO", "10,80")],
    )

    # single-phase ad valorem: the base is an amount and the rates are
    # percentages, with the IBS split in UF and Município
    assert ad_valorem.tax_bases == [
        LabeledValue("ICMS", "1.000,00"),
        LabeledValue("IBS / CBS", "1.000,00"),
        LabeledValue("IBS / CBS RETEN", "400,00"),
    ]
    assert ad_valorem.tax_rates == (
        [
            LabeledValue("ICMS", "12,00%"),
            LabeledValue("IBS UF", "0,05%"),
            LabeledValue("IBS MUN", "0,05%"),
            LabeledValue("IBS RETEN", "0,10%"),
        ],
        [LabeledValue("CBS", "8,80%"), LabeledValue("CBS RETEN", "8,80%")],
    )
    assert ad_valorem.tax_values == (
        [
            LabeledValue("ICMS", "120,00"),
            LabeledValue("IBS UF", "0,50"),
            LabeledValue("IBS MUN", "0,50"),
            LabeledValue("IBS RETEN", "0,40"),
        ],
        [LabeledValue("CBS", "88,00"), LabeledValue("CBS RETEN", "35,20")],
    )

    # IS with both rates: the specific one (ad rem) is printed with its
    # taxable unit, apart from the percentage, and its base is the taxable
    # quantity. vIS is the total of both, printed once.
    assert is_both_rates.tax_bases[2:] == [
        LabeledValue("IS", "1.000,00"),
        LabeledValue("IS", "200,0000 MACO"),
    ]
    assert is_both_rates.tax_rates[1] == [
        LabeledValue("CBS", "8,80%"),
        LabeledValue("IS", "10,00%"),
        LabeledValue("IS", "1,50/MACO"),
    ]
    assert is_both_rates.tax_values[1] == [
        LabeledValue("CBS", "123,20"),
        LabeledValue("IS", "400,00"),
        LabeledValue("", ""),
    ]

    # vBCIS and pIS are mandatory in the XML: zero beside a specific rate,
    # there is no ad valorem taxation to print
    assert is_specific.tax_bases[2:] == [LabeledValue("IS", "42,0000 LITRO")]
    assert is_specific.tax_rates[1] == [
        LabeledValue("CBS", "8,80%"),
        LabeledValue("IS", "0,25/LITRO"),
    ]
    assert is_specific.tax_values[1] == [
        LabeledValue("CBS", "43,16"),
        LabeledValue("IS", "10,50"),
    ]


@pytest.mark.parametrize(
    "v_nf_tot, total",
    [
        ("<vNFTot>7785.62</vNFTot>", "7.785,62"),
        # vNFTot is optional: without it, vNF
        ("", "7.030,00"),
    ],
)
def test_danfe_note_total(load_xml, v_nf_tot, total):
    """
    VALOR TOTAL DA NOTA is vNFTot when it is informed (NT 2026.010 v1.10,
    item 4.11), in the totals and in the receipt.
    """
    xml = load_xml("danfe/nfe_rtc_2027.xml")
    xml = xml.replace("<vNFTot>7785.62</vNFTot>", v_nf_tot)
    danfe = Danfe(xml=xml)
    assert ("VALOR TOTAL DA NOTA", total) in danfe._get_note_totals_lines()[1]
    assert f"VALOR TOTAL: {total} " in danfe._get_receipt_text()


# The cases below do not fit in a fixture valid under the current schema, or
# are not what an issuer would send: they change the XML of a fixture.


def single_phase_item(load_xml, mono):
    """Item 3 of nfe_rtc.xml, with another content in gIBSCBSMono."""
    xml = re.sub(
        r"<gIBSCBSMono>.*?</gIBSCBSMono>",
        f"<gIBSCBSMono>{mono}</gIBSCBSMono>",
        load_xml("danfe/nfe_rtc.xml"),
        flags=re.DOTALL,
    )
    return Danfe(xml=xml).products[2]


def test_danfe_single_phase_until_pl_010e(load_xml):
    """
    Until PL_010e the subgroups came right under gIBSCBSMono, each one with
    the fields of IBS and CBS.
    """
    product = single_phase_item(
        load_xml,
        """
        <gMonoPadrao>
            <qBCMono>500.0000</qBCMono>
            <adRemIBS>0.0050</adRemIBS>
            <adRemCBS>0.0450</adRemCBS>
            <vIBSMono>2.50</vIBSMono>
            <vCBSMono>22.50</vCBSMono>
        </gMonoPadrao>
        <vTotIBSMonoItem>2.50</vTotIBSMonoItem>
        <vTotCBSMonoItem>22.50</vTotCBSMonoItem>
        """,
    )
    assert product.tax_bases == [LabeledValue("IBS / CBS", "500,0000")]
    assert product.tax_rates == (
        [LabeledValue("IBS", "0,005")],
        [LabeledValue("CBS", "0,045")],
    )
    assert product.tax_values == (
        [LabeledValue("IBS", "2,50")],
        [LabeledValue("CBS", "22,50")],
    )


def test_danfe_single_phase_one_tax(load_xml):
    """Only the tax whose group is informed is printed, with its own base."""
    product = single_phase_item(
        load_xml,
        """
        <gIBSMonoAdRem>
            <gMonoPadrao>
                <qBCMono>500.0000</qBCMono>
                <adRemIBS>0.0050</adRemIBS>
                <vIBSMono>2.50</vIBSMono>
            </gMonoPadrao>
        </gIBSMonoAdRem>
        <vTotIBSMonoItem>2.50</vTotIBSMonoItem>
        <vTotCBSMonoItem>0.00</vTotCBSMonoItem>
        """,
    )
    assert product.tax_bases == [LabeledValue("IBS", "500,0000")]
    assert product.tax_rates == ([LabeledValue("IBS", "0,005")], [])
    assert product.tax_values == ([LabeledValue("IBS", "2,50")], [])


def test_danfe_selective_tax_specific_rate_other_tags(load_xml, load_danfe):
    # without the taxable unit and quantity, only the rate is left to print
    xml = load_xml("danfe/nfe_rtc_2027.xml")
    xml = xml.replace("<uTrib>LITRO</uTrib>", "")
    xml = xml.replace("<qTrib>42.0000</qTrib>", "")
    product = Danfe(xml=xml).products[5]
    assert LabeledValue("IS", "0,25") in product.tax_rates[1]
    assert not [base for base in product.tax_bases if base.label == "IS"]

    # pISEspec, the tag of the specific rate before PL_010e
    product = load_danfe("nfe_reforma_tributaria.xml").products[0]
    assert LabeledValue("IS", "4,7500 KG") in product.tax_bases
    assert LabeledValue("IS", "2,50/KG") in product.tax_rates[1]


def product_row_cells(danfe, product, description_width=None):
    """Text and font style of the lines of each cell of the item."""
    col_widths = danfe._all_product_col_widths(danfe.product_col_widths)
    if description_width:
        col_widths[0] = description_width
    with danfe._product_cell_margin():
        cells = danfe._product_row_cells(product, col_widths, danfe.pair_item_taxes)
    return [
        [
            [(plain_spaces(text), style) for _, _, text, _, style in line]
            for line in cell
        ]
        for cell in cells
    ]


def test_danfe_product_code_in_description(load_danfe):
    """
    The table has no column for the product code, as in the reference layout
    of NT 2026.010: it is printed in bold where the description starts.
    """
    danfe = load_danfe("nfe_rtc.xml")
    product = danfe.products[0]
    assert danfe._product_titles()[0] == "DESCRIÇÃO DO PRODUTO / SERVIÇO"

    # NCM and cClassTrib follow on the same line, each one kept whole
    description = product_row_cells(danfe, product)[0]
    assert description == [
        [
            ("1001:", "B"),
            ("PARAFUSO SEXTAVADO ACO INOX M8 X 40MM", ""),
            ("[NCM 73181500]", ""),
        ],
        [("[cClassTrib 000001]", "")],
    ]

    # the words that do not fit beside the code go to the lines below it
    description = product_row_cells(danfe, product, description_width=40)[0]
    assert description == [
        [("1001:", "B"), ("PARAFUSO SEXTAVADO ACO", "")],
        [("INOX M8 X 40MM", ""), ("[NCM 73181500]", "")],
        [("[cClassTrib 000001]", "")],
    ]


def test_danfe_additional_info_on_its_own_line(load_danfe):
    """
    The fields of the item follow its name on the same line, except the free
    text of infAdProd: in italic, on its own line, with NCM and cClassTrib
    after it.
    """
    danfe = load_danfe("nfe_rtc.xml")
    description = product_row_cells(danfe, danfe.products[3])[0]
    assert description == [
        [
            ("4004:", "B"),
            ("LIVRO DIDATICO MATEMATICA ENSINO FUNDAMENTAL VOLUME UNICO", ""),
        ],
        [("EDICAO REVISADA", "")],
        [
            ("Imunidade de livros, jornais e periodicos.", "I"),
            ("[NCM 49019900] [cClassTrib 410001]", ""),
        ],
    ]


def test_danfe_product_without_code(load_xml):
    xml = load_xml("danfe/nfe_rtc.xml").replace("<cProd>1001</cProd>", "<cProd/>")
    danfe = Danfe(xml=xml, config=DanfeConfig(layout=DanfeLayout.NT_2026_010))

    description = product_row_cells(danfe, danfe.products[0])[0]
    assert description[0][0] == ("PARAFUSO SEXTAVADO ACO INOX M8 X 40MM", "")


def test_danfe_long_product_code(load_xml):
    """A code wider than the description is wrapped, all of it in bold."""
    xml = load_xml("danfe/nfe_rtc.xml").replace(
        "<cProd>1001</cProd>", f"<cProd>{'A' * 60}</cProd>"
    )
    danfe = Danfe(xml=xml, config=DanfeConfig(layout=DanfeLayout.NT_2026_010))

    description = product_row_cells(danfe, danfe.products[0], description_width=50)[0]
    code = [line for line in description if line[0][1] == "B"]
    assert len(code) > 1
    assert "".join(line[0][0] for line in code) == "A" * 60 + ":"


def test_danfe_product_columns_follow_content(load_xml):
    """
    The columns after the description are as wide as their content, which is
    never wrapped, and the description takes the rest of the table.
    """
    config = DanfeConfig(layout=DanfeLayout.NT_2026_010)
    xml = load_xml("danfe/nfe_rtc.xml")
    danfe = Danfe(xml=xml, config=config)

    col_widths = danfe._all_product_col_widths(danfe.product_col_widths)
    assert sum(col_widths) == pytest.approx(danfe.edw)
    assert col_widths[0] > PRODUCT_DESCRIPTION_MIN_WIDTH
    for product in danfe.products:
        _, cst_cfop, qty_unit, unit_price, total_price, tax_bases, *_ = (
            product_row_cells(danfe, product)
        )
        assert len(cst_cfop) == len(product.cst_cfop)
        assert [line[0][0] for line in qty_unit] == product.qty_unit.split("\n")
        assert [line[0][0] for line in unit_price] == product.unit_price.split("\n")
        assert total_price == [[(product.total_price, "")]]
        assert len(tax_bases) == len(product.tax_bases)

    # a wider value takes the width from the description
    xml = xml.replace(
        "<vUnCom>2.5000000000</vUnCom>", "<vUnCom>1234567.5000000000</vUnCom>"
    )
    wider = Danfe(xml=xml, config=config).product_col_widths
    unit_price = 2
    assert wider[unit_price] > danfe.product_col_widths[unit_price]
    assert [w for i, w in enumerate(wider) if i != unit_price] == [
        w for i, w in enumerate(danfe.product_col_widths) if i != unit_price
    ]


@pytest.mark.parametrize(
    "font_size, pair_item_taxes",
    [(FontSize.SMALL, True), (FontSize.BIG, False)],
)
def test_danfe_item_taxes_per_line(load_danfe, font_size, pair_item_taxes):
    """
    The item taxes are printed two per line, or one per line when the table
    gets shorter with the width that this leaves to the description.
    """
    danfe = load_danfe(
        "nfe_reforma_tributaria.xml", config=DanfeConfig(font_size=font_size)
    )
    assert danfe.pair_item_taxes is pair_item_taxes
    for product in danfe.products:
        *_, tax_rates, tax_values = product_row_cells(danfe, product)
        taxes = sum(map(len, product.tax_rates))
        lines = max(map(len, product.tax_rates)) if pair_item_taxes else taxes
        assert len(tax_rates) == len(tax_values) == lines


@pytest.mark.parametrize("margin, shrunk", [(15, False), (35, True)])
def test_danfe_narrow_product_table(load_danfe, margin, shrunk):
    """
    When the taxes two per line would leave the description with less than
    its minimum width, they are printed one per line. If that is not enough
    the other columns get narrower than their content, which is wrapped.
    """
    config = DanfeConfig(
        font_size=FontSize.BIG, margins=Margins(left=margin, right=margin)
    )
    danfe = load_danfe("nfe_rtc.xml", config=config)
    assert danfe.pair_item_taxes is False

    description_width = danfe.edw - sum(danfe.product_col_widths)
    if shrunk:
        assert description_width == pytest.approx(PRODUCT_DESCRIPTION_MIN_WIDTH)
    else:
        assert description_width > PRODUCT_DESCRIPTION_MIN_WIDTH
    wrapped = any(
        len(product_row_cells(danfe, product)[5]) > len(product.tax_bases)
        for product in danfe.products
    )
    assert wrapped is shrunk


def test_danfe_rtc_totals(load_danfe):
    danfe = load_danfe("nfe_rtc.xml")
    assert len(danfe._get_icms_ipi_lines()) == 3
    assert danfe._get_ibs_cbs_is_lines() == [
        [
            ("VALOR DA CBS", "6,85"),
            ("VALOR DO IBS UF", "0,76"),
            ("VALOR DO IBS MUNICÍPIO", "0,00"),
            ("VALOR DO IMPOSTO SELETIVO", "48,00"),
        ],
        [
            ("VALOR DO IBS MONOFÁSICO", "2,50"),
            ("VALOR DA CBS MONOFÁSICA", "22,50"),
            ("VALOR DO IBS MONOFÁSICO POR RETENÇÃO", "0,00"),
            ("VALOR DA CBS MONOFÁSICA POR RETENÇÃO", "0,00"),
        ],
    ]


def test_danfe_without_rtc_totals(load_danfe):
    """
    Information absent from the XML is left blank instead of printed as
    zero, and the optional lines are omitted (NT 2026.010, item 4.4).
    """
    danfe = load_danfe("nfe_test_1.xml")
    assert len(danfe._get_icms_ipi_lines()) == 1
    assert danfe._get_ibs_cbs_is_lines() == [
        [
            ("VALOR DA CBS", ""),
            ("VALOR DO IBS UF", ""),
            ("VALOR DO IBS MUNICÍPIO", ""),
            ("VALOR DO IMPOSTO SELETIVO", ""),
        ]
    ]


def test_danfe_big_font_size(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
            display_branch=True,
            branch_info_prefix="=>",
            display_anp=True,
        ),
        decimal_config=DecimalConfig(
            price_precision=3,
            quantity_precision=2,
        ),
        font_size=FontSize.BIG,
    )
    danfe = load_danfe("nfe_big_font_size.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_big_font_size")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_infcpl_semicolon_newline(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
            display_branch=True,
            branch_info_prefix="=>",
            display_anp=True,
        ),
        decimal_config=DecimalConfig(
            price_precision=3,
            quantity_precision=2,
        ),
        font_size=FontSize.BIG,
        infcpl_semicolon_newline=True,
    )
    danfe = load_danfe("nfe_semicolon_line_break.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_infcpl_semicolon_newline")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_mei(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        product_description_config=ProductDescriptionConfig(
            display_anvisa=True,
            display_additional_info=False,
            display_branch=True,
            branch_info_prefix="=>",
            display_anp=True,
        ),
        decimal_config=DecimalConfig(
            price_precision=3,
            quantity_precision=2,
        ),
        font_size=FontSize.BIG,
        infcpl_semicolon_newline=True,
    )
    danfe = load_danfe("nfe_mei.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_mei")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_footer_stamp(tmp_path, load_danfe, logo_path):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        footer_stamp=FooterStamp(logo=logo_path, text="Powered by"),
    )
    danfe = load_danfe("nfe_test_1.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_footer_stamp")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_footer_stamp_text_only(tmp_path, load_danfe):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        footer_stamp=FooterStamp(text="Powered by Engenere"),
    )
    danfe = load_danfe("nfe_test_1.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_footer_stamp_text_only")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_footer_stamp_logo_only(tmp_path, load_danfe, logo_path):
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        footer_stamp=FooterStamp(logo=logo_path),
    )
    danfe = load_danfe("nfe_test_1.xml", config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_footer_stamp_logo_only")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_footer_stamp_multipage(tmp_path, load_danfe, logo_path):
    """
    Footer stamp must appear on all pages, including continuation pages for
    products and for additional data.
    """
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        footer_stamp=FooterStamp(logo=logo_path, text="Powered by"),
    )
    danfe = load_danfe(
        "nfe_additional_info_continuation_in_next_page.xml", config=config
    )
    pdf_path = get_pdf_output_path("danfe", "danfe_footer_stamp_multipage")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_default_footer_stamp_emits_no_warning():
    """
    A default (empty) FooterStamp must not emit any warning, even when the
    bottom margin is small.
    """
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        layout=DanfeLayout.NT_2026_010,
    )
    with open("tests/fixtures/danfe/nfe_test_1.xml", encoding="utf8") as f:
        xml = f.read()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        Danfe(xml=xml, config=config)


def test_danfe_retirada(tmp_path, load_danfe):
    """
    Tests the creation of a DANFE for an NF-e that has only the pickup
    location group (retirada), without the delivery location group (entrega).
    """
    danfe = load_danfe("nfe_retirada.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_retirada")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_retirada_entrega(tmp_path, load_danfe):
    """
    Tests the creation of a DANFE for an NF-e that has both the pickup
    location group (retirada) and the delivery location group (entrega).
    Both blocks must be rendered in the document. Regression test for
    issue #169.
    """
    danfe = load_danfe("nfe_retirada_entrega.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_retirada_entrega")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_cnpj_alfanumerico(tmp_path, load_danfe):
    danfe = load_danfe("danfe_cnpj_alfanumerico.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_cnpj_alfanumerico")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


@pytest.mark.parametrize("receipt_pos", [ReceiptPosition.TOP, ReceiptPosition.BOTTOM])
def test_danfe_carrier_receipt(tmp_path, load_danfe, receipt_pos):
    """
    With carrier_receipt enabled and a carrier informed in the NF-e, an extra
    collection receipt (canhoto de coleta) is printed at the page edge, next
    to the delivery receipt (canhoto de entrega). Issue #197.
    """
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        receipt_pos=receipt_pos,
        carrier_receipt=True,
    )
    danfe = load_danfe("nfe_mei.xml", config=config)
    pdf_path = get_pdf_output_path(
        "danfe", f"danfe_carrier_receipt_{receipt_pos.value}"
    )
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_carrier_receipt_landscape(tmp_path, load_xml):
    xml = load_xml("danfe/nfe_mei.xml").replace("<tpImp>1</tpImp>", "<tpImp>2</tpImp>")
    config = DanfeConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        carrier_receipt=True,
        layout=DanfeLayout.NT_2026_010,
    )
    danfe = Danfe(xml=xml, config=config)
    pdf_path = get_pdf_output_path("danfe", "danfe_carrier_receipt_landscape")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_carrier_receipt_without_carrier(tmp_path, load_danfe):
    """
    Without a carrier informed in the NF-e, only the regular receipt is
    printed, even with carrier_receipt enabled.
    """
    danfe = load_danfe("nfe_test_1.xml", config=DanfeConfig(carrier_receipt=True))
    assert danfe.receipt_kinds == ["default"]
    pdf_path = get_pdf_output_path("danfe", "danfe_default")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_multiple_volumes(tmp_path, load_danfe):
    """
    With several vol groups, the volumes line sums quantity and weights and
    lists the distinct species (issue #232).
    """
    danfe = load_danfe("nfe_multiple_volumes.xml")
    pdf_path = get_pdf_output_path("danfe", "danfe_multiple_volumes")
    assert_pdf_equal(danfe, pdf_path, tmp_path)


def test_danfe_many_volumes(tmp_path, load_xml):
    """
    Beyond MAX_VOLUME_LINES, the remaining volumes are listed in the
    additional data instead of growing the carrier block.
    """
    xml = load_xml("danfe/nfe_multiple_volumes.xml")
    extra = "".join(
        f"<vol><qVol>{i}</qVol><esp>CAIXA</esp><marca>ACME</marca><nVol>{i:03d}"
        f"</nVol><pesoL>1.000</pesoL><pesoB>1.500</pesoB></vol>"
        for i in range(4, 12)
    )
    xml = xml.replace("</transp>", extra + "</transp>")
    danfe = Danfe(xml=xml, config=DanfeConfig(layout=DanfeLayout.NT_2026_010))
    assert len(danfe.volumes) == 11
    pdf_path = get_pdf_output_path("danfe", "danfe_many_volumes")
    assert_pdf_equal(danfe, pdf_path, tmp_path)
