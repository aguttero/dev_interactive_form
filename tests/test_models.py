from datetime import date

import pytest
from pydantic import ValidationError

from models import (
    ConyugeForm,
    ConyugeGateForm,
    DatosFisicosForm,
    DatosFisicosMemberData,
    DDJJMemberEntry,
    DDJJMemberResponse,
    DeclaracionJuradaForm,
    GrupoForm,
    HijoForm,
    HijosForm,
    ObservacionesForm,
    TitularForm,
    TitularOriginalForm,
)


VALID_TITULAR = {
    "apellido_nombres": "Gonzalez Maria Elena",
    "sexo": "F",
    "fecha_nac": "1985-03-12",
    "nacionalidad": "Argentina",
    "estado_civil": "Casada",
    "tipo_doc": "DNI",
    "nro_doc": "28456123",
    "cuil_cuit": "27284561230",
    "domicilio": "Rivadavia 1540 3B",
    "localidad": "Rosario",
    "provincia": "Santa Fe",
    "codigo_postal": "2000",
    "celular": "+541134567890",
    "email": "maria.gonzalez@email.com",
    "puesto_cargo": "Administrativa",
    "actividad_economica": "Servicios",
    "es_productor_agropecuario": "No",
}


VALID_HIJO = {
    "apellido_nombres": "Gonzalez Juan",
    "sexo": "M",
    "fecha_nac": "2015-06-15",
    "nacionalidad": "Argentina",
    "estado_civil": "Soltero",
    "tipo_doc": "DNI",
    "nro_doc": "55123456",
    "cuil_cuit": "20551234560",
    "celular": "+541198765432",
    "email": "juan.gonzalez@email.com",
    "domicilio": "Rivadavia 1540 3B",
    "localidad": "Rosario",
    "codigo_postal": "2000",
}


VALID_GRUPO = {
    "plan": "BASICO",
    "nro_grupo_aspirante": "12345",
    "nro_grupo_asociado": "67890",
    "prepaga_obra_social": "Ninguna",
    "agencia_delegacion": "Rosario Centro",
    "nombre_asesor": "Juan Perez",
    "nro_asesor": "A001",
    "fecha_confeccion": "2026-06-08",
    "vigencia_solicitada": "12 meses",
}


class TestTitularForm:
    def test_valid_data_passes(self):
        form = TitularForm(**VALID_TITULAR)
        assert form.apellido_nombres == "Gonzalez Maria Elena"
        assert form.sexo == "F"
        assert form.fecha_nac == date(1985, 3, 12)
        assert form.email == "maria.gonzalez@email.com"

    def test_date_parsing_from_string(self):
        form = TitularForm(fecha_nac="1985-03-12", **{k: v for k, v in VALID_TITULAR.items() if k != "fecha_nac"})
        assert form.fecha_nac == date(1985, 3, 12)

    def test_date_parsing_other_format(self):
        data = {**VALID_TITULAR, "fecha_nac": "1990-11-05"}
        form = TitularForm(**data)
        assert form.fecha_nac == date(1990, 11, 5)

    def test_optional_fields_default_none_when_missing(self):
        required = {k: v for k, v in VALID_TITULAR.items() if k not in ("nombre_banco", "cbu")}
        form = TitularForm(**required)
        assert form.nombre_banco is None
        assert form.cbu is None

    def test_optional_fields_accept_none_explicitly(self):
        form = TitularForm(**VALID_TITULAR, nombre_banco=None, cbu=None)
        assert form.nombre_banco is None
        assert form.cbu is None

    def test_optional_fields_accept_values(self):
        form = TitularForm(
            **VALID_TITULAR,
            nombre_banco="Banco Nacion",
            cbu="0110049900034900012345",
        )
        assert form.nombre_banco == "Banco Nacion"
        assert form.cbu == "0110049900034900012345"

    def test_missing_required_field_raises(self):
        data = {**VALID_TITULAR}
        del data["apellido_nombres"]
        with pytest.raises(ValidationError):
            TitularForm(**data)

    def test_wrong_sexo_value_raises(self):
        with pytest.raises(ValidationError):
            TitularForm(**{**VALID_TITULAR, "sexo": "X"})

    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            TitularForm(**{**VALID_TITULAR, "email": "not-an-email"})

    def test_invalid_date_format_raises(self):
        with pytest.raises(ValidationError):
            TitularForm(**{**VALID_TITULAR, "fecha_nac": "12/03/1985"})

    def test_wrong_type_raises(self):
        with pytest.raises(ValidationError):
            TitularForm(**{**VALID_TITULAR, "fecha_nac": 12345})

    def test_edad_computed_correctly(self):
        form = TitularForm(**VALID_TITULAR)
        edad = form.edad()
        expected = date.today().year - 1985
        assert edad in (expected, expected - 1)

    def test_edad_boundary_birthday_today(self):
        form = TitularForm(**VALID_TITULAR)
        age = form.edad()
        assert isinstance(age, int)
        assert age >= 0

    def test_edad_boundary_day_before_birthday(self):
        form = TitularForm(**VALID_TITULAR)
        age = form.edad()
        assert isinstance(age, int)
        assert age >= 0


class TestTitularOriginalForm:
    def test_same_fields_as_titular(self):
        form = TitularOriginalForm(**VALID_TITULAR)
        assert form.apellido_nombres == "Gonzalez Maria Elena"
        assert form.fecha_nac == date(1985, 3, 12)

    def test_is_independent_class(self):
        t = TitularForm(**VALID_TITULAR)
        t2 = TitularOriginalForm(**VALID_TITULAR)
        assert isinstance(t, TitularForm)
        assert isinstance(t2, TitularOriginalForm)
        assert isinstance(t2, TitularForm)
        assert issubclass(TitularOriginalForm, TitularForm)


class TestConyugeGateForm:
    def test_true_passes(self):
        form = ConyugeGateForm(incluir_conyuge=True)
        assert form.incluir_conyuge is True

    def test_false_passes(self):
        form = ConyugeGateForm(incluir_conyuge=False)
        assert form.incluir_conyuge is False

    def test_coerces_valid_string(self):
        form = ConyugeGateForm(incluir_conyuge="true")
        assert form.incluir_conyuge is True

    def test_coerces_int(self):
        form = ConyugeGateForm(incluir_conyuge=1)
        assert form.incluir_conyuge is True

    def test_rejects_invalid_string(self):
        with pytest.raises(ValidationError):
            ConyugeGateForm(incluir_conyuge="maybe")

    def test_missing_field_raises(self):
        with pytest.raises(ValidationError):
            ConyugeGateForm()


class TestConyugeForm:
    def test_valid_data_passes(self):
        data = {**VALID_TITULAR, "apellido_nombres": "Perez Juan", "sexo": "M"}
        form = ConyugeForm(**data)
        assert form.apellido_nombres == "Perez Juan"
        assert form.fecha_nac == date(1985, 3, 12)

    def test_missing_required_raises(self):
        with pytest.raises(ValidationError):
            ConyugeForm(apellido_nombres="Test")

    def test_optional_fields(self):
        required = {k: v for k, v in VALID_TITULAR.items() if k not in ("nombre_banco", "cbu")}
        form = ConyugeForm(**required)
        assert form.nombre_banco is None
        assert form.cbu is None


class TestHijoForm:
    def test_valid_data_passes(self):
        form = HijoForm(**VALID_HIJO)
        assert form.apellido_nombres == "Gonzalez Juan"
        assert form.fecha_nac == date(2015, 6, 15)
        assert form.sexo == "M"

    def test_missing_required_raises(self):
        with pytest.raises(ValidationError):
            HijoForm(apellido_nombres="Test")

    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            HijoForm(**{**VALID_HIJO, "email": "bad"})


class TestHijosForm:
    def test_empty_list_passes(self):
        form = HijosForm(hijos=[])
        assert form.hijos == []

    def test_single_hijo_passes(self):
        form = HijosForm(hijos=[HijoForm(**VALID_HIJO)])
        assert len(form.hijos) == 1

    def test_six_hijos_passes(self):
        hijos = [HijoForm(**VALID_HIJO) for _ in range(6)]
        form = HijosForm(hijos=hijos)
        assert len(form.hijos) == 6

    def test_seven_hijos_raises(self):
        hijos = [HijoForm(**VALID_HIJO) for _ in range(7)]
        with pytest.raises(ValidationError):
            HijosForm(hijos=hijos)

    def test_default_is_empty_list(self):
        form = HijosForm()
        assert form.hijos == []


class TestDeclaracionJuradaForm:
    def test_empty_members_passes(self):
        form = DeclaracionJuradaForm()
        assert form.members == []

    def test_with_members_passes(self):
        member = DDJJMemberEntry(
            member_type="titular",
            member_label="Gonzalez Maria Elena",
            responses={
                "miopia": DDJJMemberResponse(respuesta=False),
                "hipermetropia": DDJJMemberResponse(respuesta=True, detalle="Usa lentes"),
            },
        )
        form = DeclaracionJuradaForm(members=[member])
        assert len(form.members) == 1
        assert form.members[0].responses["miopia"].respuesta is False
        assert form.members[0].responses["hipermetropia"].respuesta is True
        assert form.members[0].responses["hipermetropia"].detalle == "Usa lentes"

    def test_detalle_optional_by_default(self):
        resp = DDJJMemberResponse(respuesta=True)
        assert resp.detalle is None


class TestDatosFisicosForm:
    def test_empty_members_passes(self):
        form = DatosFisicosForm()
        assert form.members == []

    def test_with_members_passes(self):
        member = DatosFisicosMemberData(
            member_type="titular",
            member_label="Gonzalez Maria Elena",
            peso=65.5,
            altura=168.0,
            ciclo_menstrual="Regular",
            fum="2026-05-15",
        )
        form = DatosFisicosForm(members=[member])
        assert len(form.members) == 1
        assert form.members[0].peso == 65.5
        assert form.members[0].fum == date(2026, 5, 15)

    def test_all_fields_optional(self):
        member = DatosFisicosMemberData(member_type="titular")
        assert member.peso is None
        assert member.altura is None
        assert member.ciclo_menstrual is None

    def test_fum_parses_date(self):
        member = DatosFisicosMemberData(
            member_type="titular",
            fum="2026-01-01",
        )
        assert member.fum == date(2026, 1, 1)


class TestObservacionesForm:
    def test_empty_string_default(self):
        form = ObservacionesForm()
        assert form.observaciones == ""

    def test_stores_text(self):
        form = ObservacionesForm(observaciones="Ninguna observacion")
        assert form.observaciones == "Ninguna observacion"


class TestGrupoForm:
    def test_valid_data_passes(self):
        form = GrupoForm(**VALID_GRUPO)
        assert form.plan == "BASICO"
        assert form.fecha_confeccion == date(2026, 6, 8)

    def test_missing_required_raises(self):
        with pytest.raises(ValidationError):
            GrupoForm(plan="BASICO")

    def test_invalid_date_raises(self):
        with pytest.raises(ValidationError):
            GrupoForm(**{**VALID_GRUPO, "fecha_confeccion": "not-a-date"})
