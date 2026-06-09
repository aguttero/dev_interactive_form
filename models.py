from datetime import date
from typing import Any, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, model_validator


class TitularForm(BaseModel):
    apellido_nombres: str
    sexo: Literal["M", "F"]
    fecha_nac: date
    nacionalidad: str
    estado_civil: str
    tipo_doc: str
    nro_doc: str
    cuil_cuit: str
    domicilio: str
    localidad: str
    provincia: str
    codigo_postal: str
    celular: str
    email: EmailStr
    puesto_cargo: str
    actividad_economica: str
    es_productor_agropecuario: str
    nombre_banco: Optional[str] = None
    cbu: Optional[str] = None

    @model_validator(mode="after")
    def compute_edad(self) -> "TitularForm":
        return self

    def edad(self) -> int:
        today = date.today()
        age = today.year - self.fecha_nac.year
        if (today.month, today.day) < (self.fecha_nac.month, self.fecha_nac.day):
            age -= 1
        return age


class TitularOriginalForm(TitularForm):
    pass


class ConyugeGateForm(BaseModel):
    incluir_conyuge: bool


class ConyugeForm(BaseModel):
    apellido_nombres: str
    sexo: Literal["M", "F"]
    fecha_nac: date
    nacionalidad: str
    estado_civil: str
    tipo_doc: str
    nro_doc: str
    cuil_cuit: str
    domicilio: str
    localidad: str
    provincia: str
    codigo_postal: str
    celular: str
    email: EmailStr
    puesto_cargo: str
    actividad_economica: str
    es_productor_agropecuario: str
    nombre_banco: Optional[str] = None
    cbu: Optional[str] = None

    def edad(self) -> int:
        today = date.today()
        age = today.year - self.fecha_nac.year
        if (today.month, today.day) < (self.fecha_nac.month, self.fecha_nac.day):
            age -= 1
        return age


class HijoForm(BaseModel):
    apellido_nombres: str
    sexo: Literal["M", "F"]
    fecha_nac: date
    nacionalidad: str
    estado_civil: str
    tipo_doc: str
    nro_doc: str
    cuil_cuit: str
    celular: str
    email: EmailStr
    domicilio: str
    localidad: str
    codigo_postal: str

    def edad(self) -> int:
        today = date.today()
        age = today.year - self.fecha_nac.year
        if (today.month, today.day) < (self.fecha_nac.month, self.fecha_nac.day):
            age -= 1
        return age


class HijosForm(BaseModel):
    hijos: list[HijoForm] = Field(default_factory=list, max_length=6)


class DDJJMemberResponse(BaseModel):
    respuesta: bool = False
    detalle: Optional[str] = None


class DDJJMemberEntry(BaseModel):
    member_type: str
    member_label: str = ""
    responses: dict[str, DDJJMemberResponse] = Field(default_factory=dict)


class DeclaracionJuradaForm(BaseModel):
    members: list[DDJJMemberEntry] = Field(default_factory=list)


class DatosFisicosMemberData(BaseModel):
    member_type: str
    member_label: str = ""
    peso: Optional[float] = None
    altura: Optional[float] = None
    ciclo_menstrual: Optional[str] = None
    fum: Optional[date] = None
    fum_irregular: Optional[bool] = None
    motivo_ausencia_fum: Optional[str] = None


class DatosFisicosForm(BaseModel):
    members: list[DatosFisicosMemberData] = Field(default_factory=list)


class ObservacionesForm(BaseModel):
    observaciones: str = ""


class GrupoForm(BaseModel):
    plan: str
    nro_grupo_aspirante: str
    nro_grupo_asociado: str
    prepaga_obra_social: str
    agencia_delegacion: str
    nombre_asesor: str
    nro_asesor: str
    fecha_confeccion: date
    vigencia_solicitada: str
