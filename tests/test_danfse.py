import re

import pytest

from brazilfiscalreport.danfse import (
    Danfse,
    DanfseConfig,
    Margins,
)
from brazilfiscalreport.danfse.danfse import (
    INFO_VAR_LIMIT,
    complementary_text,
    contributor_info_limit,
)
from tests.conftest import assert_pdf_equal, get_pdf_output_path


@pytest.fixture
def load_danfse(load_xml):
    def _load_danfse(filename, config=None):
        xml_content = load_xml(f"danfse/{filename}")
        return Danfse(xml=xml_content, config=config)

    return _load_danfse


def test_danfse_default(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
    )
    danfse = load_danfse("nfse_test_prod.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_default_prod")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_default_hom(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
    )
    danfse = load_danfse("nfse_test_hom.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_default_hom")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_intermediary(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
    )
    danfse = load_danfse("nfse_test_interm.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_intermediary")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_minimal(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
    )
    danfse = load_danfse("nfse_test_minimal.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_minimal")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_rtc(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        display_canhoto=True,
    )
    danfse = load_danfse("nfse_test_rtc.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_rtc")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_replaced(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
        watermark_replaced=True,
    )
    danfse = load_danfse("nfse_test_rtc.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_replaced")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_cancelled(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2), watermark_cancelled=True
    )
    danfse = load_danfse("nfse_test_prod.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_cancelled_prod")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_cancelled_hom(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2), watermark_cancelled=True
    )
    danfse = load_danfse("nfse_test_hom.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_cancelled_hom")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_cnpj_alfanumerico(tmp_path, load_danfse):
    config = DanfseConfig(
        margins=Margins(top=2, right=2, bottom=2, left=2),
    )
    danfse = load_danfse("nfse_test_cnpj_alfanumerico.xml", config=config)
    pdf_path = get_pdf_output_path("danfse", "danfse_cnpj_alfanumerico")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_rtc_valid_xsd(tmp_path, load_danfse):
    """IBS/CBS block read from a NFS-e that is valid against the official XSD.

    The fixture `nfse_rtc_valid.xml` carries a real `infNFSe/IBSCBS` group and
    was validated against `Schemas/1.01/NFSe_v1.01.xsd` from the package
    `nfse-esquemas_xsd-v1-01-20260209.zip` (gov.br/nfse, documentacao-tecnica,
    documentacao-atual). The XSD is not vendored. The only deviation is the
    pattern of `TSSerieDPS` (`^0{0,4}\\d{1,5}$`), whose literal anchors make
    every value fail in strict XSD engines; validate with that pattern written
    without `^` and `$`. The `ds:Signature` is a structural placeholder.
    """
    config = DanfseConfig(margins=Margins(top=2, right=2, bottom=2, left=2))
    danfse = load_danfse("nfse_rtc_valid.xml", config=config)

    assert danfse.data["ibscbs"] == {
        "cst_cclasstrib": "000 / 000001",
        "ind_op": "010101 / 3550308 / São Paulo / SP",
        "exclusions": "R$ 460,00",
        "bc_after": "R$ 9.040,00",
        "red_aliq": "10,00% / 10,00% / 10,00%",
        "aliq_ibs": "5,00% / 2,00%",
        "aliq_efet_mun": "1,80%",
        "v_ibs_mun": "R$ 162,72",
        "aliq_efet_uf": "4,50%",
        "v_ibs_uf": "R$ 406,80",
        "v_ibs_tot": "R$ 569,52",
        "aliq_cbs": "8,80%",
        "aliq_efet_cbs": "7,92%",
        "v_cbs": "R$ 715,97",
    }
    assert danfse.data["total_value"]["total_ibscbs"] == "R$ 1.285,49"
    assert danfse.data["total_value"]["net_value_ibscbs"] == "R$ 10.201,49"

    pdf_path = get_pdf_output_path("danfse", "danfse_rtc_valid")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


@pytest.mark.parametrize(
    ("tot_trib", "expected"),
    [
        (
            "<pTotTribSN>13.50</pTotTribSN>",
            "Alíquota no Simples Nacional: 13,50%",
        ),
        (
            "<indTotTrib>0</indTotTrib>",
            "Federais: - ; Estaduais: - ; Municipais: -",
        ),
        (
            "<vTotTrib><vTotTribFed>800.00</vTotTribFed>"
            "<vTotTribEst>0.00</vTotTribEst>"
            "<vTotTribMun>180.00</vTotTribMun></vTotTrib>",
            "Federais: R$ 800,00 ; Estaduais: R$ 0,00 ; Municipais: R$ 180,00",
        ),
        (
            "<pTotTrib><pTotTribFed>13.45</pTotTribFed>"
            "<pTotTribEst>0.00</pTotTribEst>"
            "<pTotTribMun>4.18</pTotTribMun></pTotTrib>",
            "Federais: 13,45% ; Estaduais: 0,00% ; Municipais: 4,18%",
        ),
    ],
)
def test_danfse_approx_taxes(load_xml, tot_trib, expected):
    """Cada opção de `totTrib` na linha da Lei 12.741 (NT 008 v1.03, nota 12)."""
    xml, count = re.subn(
        r"<totTrib>.*?</totTrib>",
        f"<totTrib>{tot_trib}</totTrib>",
        load_xml("danfse/nfse_rtc_valid.xml"),
        flags=re.DOTALL,
    )
    assert count == 1

    approx_taxes = Danfse(xml=xml).data["complementary_info"]["approx_taxes"]
    assert approx_taxes == (
        f"Totais Aproximados dos Tributos cfe. Lei nº 12.741/2012: {expected}"
    )


def _replace_once(xml, pattern, repl):
    xml, count = re.subn(pattern, repl, xml, flags=re.DOTALL)
    assert count == 1
    return xml


def test_danfse_simples_nacional(tmp_path, load_danfse):
    """Campos do Simples Nacional do leiaute v2.1 (NT 008 v1.03.01)."""
    danfse = load_danfse("nfse_simples_nacional.xml")

    issuer = danfse.data["issuer"]
    assert issuer["simples"] == "Optante - Microempresa ou Empresa de ..."
    assert issuer["tax_regim"] == (
        "Regime de apuração dos tributos federais e municipal pelo Simples Nacional"
    )
    assert issuer["ibscbs_regim"] == "IBS e CBS apurados pelo SN"
    assert danfse.data["service"]["sn_activity"] == (
        "Prestação de serviços da área da construção civil relacionados "
        "nos subitens 7.02 e 7.05 da lista anexa à LC 116/2003 - Anexo III"
    )
    assert danfse.data["simples_nacional"] == {
        "suppressed": False,
        "gross_revenue": "R$ 10.000,00",
        "show_taxes": True,
        "aliq_ibs": "0,60%",
        "v_ibs": "R$ 60,00",
        "aliq_cbs": "0,40%",
        "v_cbs": "R$ 40,00",
    }
    # Total de Ajustes do ISSQN vem de vAjusteBC/vAjusteBCISSQN.
    assert danfse.data["municipal_taxes"]["deduct_reduc_amount"] == "R$ 2.000,00"
    assert danfse.data["complementary_info"]["segments"] == [
        "Inf. Cont.: Materiais fornecidos pelo prestador deduzidos da base "
        "de cálculo do ISSQN.",
        "Inf. Obra - CIB: 1A2B3C4D",
        "Insc. Imob.: IM-000321",
    ]

    pdf_path = get_pdf_output_path("danfse", "danfse_simples_nacional")
    assert_pdf_equal(danfse, pdf_path, tmp_path)


def test_danfse_simples_nacional_block(load_xml):
    """O bloco só some para o não optante (item 2.3.3 e Notas 5 e 6)."""
    non_optant = Danfse(xml=load_xml("danfse/nfse_rtc_valid.xml"))
    assert non_optant.data["simples_nacional"]["suppressed"]

    # Optante sem os valores na NFS-e: bloco impresso, linha do IBS/CBS não.
    optant = Danfse(xml=load_xml("danfse/nfse_test_interm.xml"))
    assert optant.data["simples_nacional"] == {
        "suppressed": False,
        "gross_revenue": "-",
        "show_taxes": False,
        "aliq_ibs": "-",
        "v_ibs": "-",
        "aliq_cbs": "-",
        "v_cbs": "-",
    }


def test_danfse_sn_activity_unknown_code(load_xml):
    xml = _replace_once(
        load_xml("danfse/nfse_simples_nacional.xml"),
        r"<cAtvSN>12</cAtvSN>",
        "<cAtvSN>07</cAtvSN>",
    )
    assert (
        Danfse(xml=xml)
        .data["service"]["sn_activity"]
        .startswith("Prestação de serviços, cessão de direitos")
    )
    xml = xml.replace("<cAtvSN>07</cAtvSN>", "<cAtvSN>99</cAtvSN>")
    assert Danfse(xml=xml).data["service"]["sn_activity"] == "99"


def test_danfse_adjustments_previous_layout(load_xml):
    """Leiaute anterior à NT 009: vCalcDR + vCalcReeRepRes."""
    data = Danfse(xml=load_xml("danfse/nfse_rtc_valid.xml")).data
    assert data["municipal_taxes"]["deduct_reduc_amount"] == "R$ 120,00"
    assert data["ibscbs"]["exclusions"] == "R$ 460,00"


def test_danfse_ibscbs_adjustments_without_sign(load_xml):
    """O ajuste de comércio exterior pode deixar o total negativo."""
    xml = _replace_once(
        load_xml("danfse/nfse_simples_nacional.xml"),
        r"<vAjusteBCISSQN>2000.00</vAjusteBCISSQN>",
        "<vAjusteBCISSQN>2000.00</vAjusteBCISSQN>"
        "<vAjusteBCIBSCBSComExt>-500.00</vAjusteBCIBSCBSComExt>",
    )
    # vISSQN 160,00 + ajuste de comércio exterior -500,00
    assert Danfse(xml=xml).data["ibscbs"]["exclusions"] == "R$ 340,00"


def test_danfse_net_value_without_ibscbs(load_xml):
    """Sem IBSCBS na DPS, o valor líquido + IBS/CBS repete o vLiq."""
    total = Danfse(xml=load_xml("danfse/nfse_test_prod.xml")).data["total_value"]
    assert total["net_value_ibscbs"] == total["net_value"] != "-"


def test_danfse_dest_group_in_inf_dps(load_xml):
    """A NT 009 levou indDest e dest do IBSCBS para infDPS."""
    xml = _replace_once(
        load_xml("danfse/nfse_simples_nacional.xml"),
        r"<indDest>0</indDest>",
        "<indDest>1</indDest><dest><CNPJ>11444777000161</CNPJ>"
        "<xNome>Destinatário Exemplo Ltda</xNome></dest>",
    )
    danfse = Danfse(xml=xml)
    assert danfse.data["ind_dest"] == "1"
    assert danfse.data["dest"]["id"] == "11.444.777/0001-61"
    assert danfse.data["dest"]["name"] == "Destinatário Exemplo Ltda"


@pytest.mark.parametrize(
    ("obra", "expected"),
    [
        ("<cObra>123456789012</cObra>", ["Inf. Obra - Cód. Obra: 123456789012"]),
        ("<cCIB>1A2B3C4D</cCIB>", ["Inf. Obra - CIB: 1A2B3C4D"]),
        (
            "<end><CEP>80010010</CEP><xLgr>Rua A</xLgr><nro>1</nro>"
            "<xBairro>Centro</xBairro></end>",
            ["Inf. Obra - CEP: 80010010"],
        ),
        (
            "<end><endExt><cEndPost>10001</cEndPost><xCidade>New York</xCidade>"
            "<xEstProvReg>NY</xEstProvReg></endExt><xLgr>5th Avenue</xLgr>"
            "<nro>700</nro><xBairro>Manhattan</xBairro></end>",
            ["Inf. Obra - CEP Ext.: 10001"],
        ),
    ],
)
def test_danfse_obra_info(load_xml, obra, expected):
    """Cada forma de identificar a obra (NT 008 v1.03.01, nota 9)."""
    xml = _replace_once(
        load_xml("danfse/nfse_simples_nacional.xml"),
        r"<obra>.*?</obra>",
        f"<obra><inscImobFisc>IM-000321</inscImobFisc>{obra}</obra>",
    )
    segments = Danfse(xml=xml).data["complementary_info"]["segments"]
    assert segments[1:] == [*expected, "Insc. Imob.: IM-000321"]


def test_danfse_imovel_info(load_xml):
    """Unidades imobiliárias do grupo Imóvel (NT 008 v1.03.01, nota 10)."""
    xml = _replace_once(
        load_xml("danfse/nfse_simples_nacional.xml"),
        r"<cIndOp>020101</cIndOp>",
        "<cIndOp>020101</cIndOp><imovel><cMun>4106902</cMun>"
        "<gUnidImob><inscImobFisc>IM-000900</inscImobFisc>"
        "<cCIB>9Z8Y7X6W</cCIB></gUnidImob>"
        "<gUnidImob><end><CEP>80010010</CEP><xLgr>Rua A</xLgr>"
        "<nro>1</nro></end></gUnidImob></imovel>",
    )
    segments = Danfse(xml=xml).data["complementary_info"]["segments"]
    assert segments[1:] == [
        "Inf. Obra - CIB: 1A2B3C4D",
        "Inf. Imóvel - CIB: 9Z8Y7X6W",
        "Inf. Imóvel - CEP: 80010010",
        "Insc. Imob.: IM-000321; IM-000900",
    ]


def test_danfse_complementary_text_cuts_contributor_first():
    """Só xInfComp é abreviado; os demais campos saem por completo."""
    others = ["Doc. Ref.: DOC-1", "Núm. Ped.: PED-77"]
    approx = "Totais Aproximados dos Tributos cfe. Lei nº 12.741/2012: -"
    contributor = "x" * 3000

    limit = contributor_info_limit(contributor, others)
    text = complementary_text(contributor, others, approx, limit, INFO_VAR_LIMIT)
    variable = text.removesuffix(f" | {approx}")
    assert len(variable) == INFO_VAR_LIMIT + len("...")
    assert variable.endswith("... | Doc. Ref.: DOC-1 | Núm. Ped.: PED-77")

    # Cabendo tudo, nada é cortado.
    assert contributor_info_limit("curto", others) == len("curto")
    assert complementary_text("curto", others, approx, 5, INFO_VAR_LIMIT) == (
        f"Inf. Cont.: curto | Doc. Ref.: DOC-1 | Núm. Ped.: PED-77 | {approx}"
    )
    assert complementary_text("", [], approx, 0, INFO_VAR_LIMIT) == approx


def test_danfse_complementary_text_fits_available_lines(load_xml):
    """Sem espaço na página, xInfComp encolhe antes dos demais campos."""
    xml = _replace_once(
        load_xml("danfse/nfse_rtc_valid.xml"),
        r"<xInfComp>.*?</xInfComp>",
        f"<xInfComp>{'palavra ' * 300}</xInfComp>",
    )
    danfse = Danfse(xml=xml)
    info = danfse.data["complementary_info"]
    others = " | ".join(info["segments"][1:])

    text = danfse._fit_complementary_text(max_lines=6)
    assert text.startswith("Inf. Cont.: palavra ")
    assert text.endswith(f"... | {others} | {info['approx_taxes']}")

    # Sem espaço nem para os demais campos, o corte geral ainda preserva a
    # linha fixa dos Totais Aproximados dos Tributos.
    text = danfse._fit_complementary_text(max_lines=1)
    assert others not in text
    assert text.endswith(f"... | {info['approx_taxes']}")
