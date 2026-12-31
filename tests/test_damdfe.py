import re

import pytest

from brazilfiscalreport.damdfe import (
    Damdfe,
    DamdfeConfig,
    Margins,
)
from tests.conftest import assert_pdf_equal, get_pdf_output_path


@pytest.fixture
def load_damdfe(load_xml):
    def _load_damdfe(filename, config=None):
        xml_content = load_xml(f"damdfe/{filename}")
        return Damdfe(xml=xml_content, config=config)

    return _load_damdfe


def test_damdfe_default(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_1.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_default")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_default_logo(tmp_path, load_damdfe, logo_path):
    damdfe_config = DamdfeConfig(
        logo=logo_path,
    )
    damdfe = load_damdfe("mdf-e_test_1.xml", config=damdfe_config)
    pdf_path = get_pdf_output_path("damdfe", "damdfe_default_logo")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_default_logo_margins(tmp_path, load_damdfe, logo_path):
    damdfe_config = DamdfeConfig(
        logo=logo_path,
        margins=Margins(top=10, right=10, bottom=10, left=10),
    )
    damdfe = load_damdfe("mdf-e_test_1.xml", config=damdfe_config)
    pdf_path = get_pdf_output_path("damdfe", "damdfe_default_logo_margins")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_no_authorization(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_2.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_no_authorization")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_modal_aereo(tmp_path, load_damdfe, logo_path):
    damdfe_config = DamdfeConfig(
        logo=logo_path,
    )
    damdfe = load_damdfe("mdf-e_test_aereo.xml", config=damdfe_config)
    pdf_path = get_pdf_output_path("damdfe", "damdfe_aereo")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_default_cte(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_3_cte.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_default_cte")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_aereo_contingencia(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_aereo_contingencia.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_aereo_contingencia")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_regime_especial_nff(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_regime_especial_nff.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_regime_especial_nff")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_default_ferroviario(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_ferroviario.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_ferroviario")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_default_aquaviario(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_aquaviario.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_aquaviario")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_multi_municipio(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_test_multi_municipio.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_multi_municipio")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_origem_destino_prestacao(tmp_path, load_damdfe):
    damdfe_config = DamdfeConfig(display_origem_destino_prestacao=True)
    damdfe = load_damdfe("mdf-e_test_1.xml", config=damdfe_config)
    pdf_path = get_pdf_output_path("damdfe", "damdfe_origem_destino_prestacao")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_reboques(tmp_path, load_damdfe):
    # The trailers are listed below the tractor, each with its own plate, UF,
    # RNTRC and RENAVAM. The UF of an owner (prop) is not the UF of the vehicle.
    damdfe = load_damdfe("mdf-e_test_reboques.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_reboques")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_cnpj_alfanumerico(tmp_path, load_damdfe):
    damdfe = load_damdfe("mdf-e_cnpj_alfanumerico.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_cnpj_alfanumerico")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_vale_pedagio_cpf(tmp_path, load_damdfe):
    # The first voucher is paid by a person (CPFPg) and the second one by a
    # company (CNPJPg): only the first is printed, so its payer must be too.
    damdfe = load_damdfe("mdf-e_test_vale_pedagio_cpf.xml")
    assert damdfe.cnpj_pag == "98765432100"
    pdf_path = get_pdf_output_path("damdfe", "damdfe_vale_pedagio_cpf")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_emitente_pessoa_fisica(load_xml):
    # A self-employed carrier or a rural producer issues the MDF-e with a CPF.
    xml, replaced = re.subn(
        r"(<emit>\s*)<CNPJ>\w+</CNPJ>",
        r"\g<1><CPF>52998224725</CPF>",
        load_xml("damdfe/mdf-e_test_1.xml"),
    )
    assert replaced == 1
    damdfe = Damdfe(xml=xml)
    damdfe.set_compression(False)
    assert b"CPF:529.982.247-25 IE:" in damdfe.output()


def test_damdfe_informacao_complementar_longa(tmp_path, load_damdfe):
    # infCpl goes up to 5000 characters: it must stay inside its own box.
    damdfe = load_damdfe("mdf-e_test_infcpl_longa.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_infcpl_longa")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)


def test_damdfe_muitos_documentos(tmp_path, load_damdfe):
    # The list of documents continues on the next pages, and so do the blocks
    # that come after it (insurance, CIOT and additional information).
    damdfe = load_damdfe("mdf-e_test_muitos_documentos.xml")
    pdf_path = get_pdf_output_path("damdfe", "damdfe_muitos_documentos")
    assert_pdf_equal(damdfe, pdf_path, tmp_path)
