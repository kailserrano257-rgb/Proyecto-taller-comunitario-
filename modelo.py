"""Modelo: clases del dominio, validaciones y persistencia en JSON."""
import json
import os

TALLERES = ["Tejido andino", "Huerto familiar", "Panadería básica"]
ARCHIVO_POR_DEFECTO = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "inscripciones.json")


class ValidacionError(Exception):
    """Se lanza cuando un dato no cumple las reglas."""


# ------------------------------------------------------------ clases
class Participante:
    """Clase base. Las subclases definen costo() y su dato adicional."""
    TIPO = "Participante"
    ETIQUETA_EXTRA = "Dato adicional"
    EDAD_MIN = 0
    EDAD_MAX = 120

    def __init__(self, nombre, dni, edad, extra, taller, telefono, id=None):
        self.id = id
        self.nombre = self._validar_nombre(nombre)
        self.dni = self._validar_dni(dni)
        self.edad = self._validar_edad(edad)
        self._asignar_extra(extra)
        self.taller = self._validar_taller(taller)
        self.telefono = self._validar_telefono(telefono)

    # --- método polimórfico: cada subclase lo implementa a su manera
    def costo(self):
        raise NotImplementedError("La subclase debe implementar costo()")

    @property
    def extra(self):
        raise NotImplementedError

    def _asignar_extra(self, valor):
        raise NotImplementedError

    # --- validaciones
    @staticmethod
    def _validar_nombre(valor):
        v = " ".join(str(valor).split())
        if len(v) < 3:
            raise ValidacionError("El nombre debe tener al menos 3 caracteres.")
        if not all(c.isalpha() or c in " .'-" for c in v):
            raise ValidacionError("El nombre solo puede tener letras y espacios.")
        return v

    @staticmethod
    def _validar_dni(valor):
        v = str(valor).strip()
        if not (v.isascii() and v.isdigit() and len(v) == 8):
            raise ValidacionError("El DNI debe tener exactamente 8 dígitos.")
        return v

    def _validar_edad(self, valor):
        try:
            v = int(str(valor).strip())
        except ValueError:
            raise ValidacionError("La edad debe ser un número entero.")
        if not self.EDAD_MIN <= v <= self.EDAD_MAX:
            raise ValidacionError(
                f"La edad de un {self.TIPO.lower()} debe estar entre "
                f"{self.EDAD_MIN} y {self.EDAD_MAX} años.")
        return v

    @staticmethod
    def _validar_taller(valor):
        if valor not in TALLERES:
            raise ValidacionError("Selecciona un taller válido.")
        return valor

    @staticmethod
    def _validar_telefono(valor):
        v = str(valor).strip()
        if not (v.isascii() and v.isdigit() and len(v) == 9 and v[0] == "9"):
            raise ValidacionError("El teléfono debe tener 9 dígitos y empezar con 9.")
        return v

    @staticmethod
    def _validar_texto(valor, etiqueta):
        v = " ".join(str(valor).split())
        if not v:
            raise ValidacionError(f"El campo «{etiqueta}» no puede estar vacío.")
        if len(v) > 60:
            raise ValidacionError(f"El campo «{etiqueta}» es demasiado largo (máx. 60).")
        return v

    def a_dict(self):
        return {"tipo": self.TIPO, "id": self.id, "nombre": self.nombre,
                "dni": self.dni, "edad": self.edad, "extra": self.extra,
                "taller": self.taller, "telefono": self.telefono}


class Estudiante(Participante):
    TIPO = "Estudiante"
    ETIQUETA_EXTRA = "Colegio o institución"
    EDAD_MIN = 5
    EDAD_MAX = 25
    COSTO = 10.0

    def _asignar_extra(self, valor):
        self.institucion = self._validar_texto(valor, self.ETIQUETA_EXTRA)

    @property
    def extra(self):
        return self.institucion

    def costo(self):
        return self.COSTO


class Adulto(Participante):
    TIPO = "Adulto"
    ETIQUETA_EXTRA = "Ocupación"
    EDAD_MIN = 18
    EDAD_MAX = 100
    COSTO = 25.0

    def _asignar_extra(self, valor):
        self.ocupacion = self._validar_texto(valor, self.ETIQUETA_EXTRA)

    @property
    def extra(self):
        return self.ocupacion

    def costo(self):
        return self.COSTO


TIPOS = {"Estudiante": Estudiante, "Adulto": Adulto}


def crear_participante(tipo, nombre, dni, edad, extra, taller, telefono, id=None):
    """Fábrica: crea la subclase correcta y valida todos los datos."""
    if tipo not in TIPOS:
        raise ValidacionError("Selecciona un tipo de participante válido.")
    return TIPOS[tipo](nombre, dni, edad, extra, taller, telefono, id)


# --------------------------------------------------------- persistencia
class GestorInscripciones:
    """Guarda la lista de participantes y la mantiene en un archivo JSON."""

    def __init__(self, archivo=ARCHIVO_POR_DEFECTO):
        self.archivo = archivo
        self.participantes = []
        self.siguiente_id = 1
        self.aviso_carga = ""
        self.cargar()

    def cargar(self):
        if not os.path.exists(self.archivo):
            return
        try:
            with open(self.archivo, encoding="utf-8") as f:
                contenido = json.load(f)
            registros = contenido["participantes"]
            self.siguiente_id = int(contenido.get("siguiente_id", 1))
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, OSError):
            # Archivo dañado: se guarda una copia y se empieza vacío.
            try:
                os.replace(self.archivo, self.archivo + ".corrupto")
            except OSError:
                pass
            self.aviso_carga = ("El archivo de datos estaba dañado. "
                                "Se guardó una copia como .corrupto y se empezó vacío.")
            return
        omitidos = 0
        for r in registros:
            try:
                self.participantes.append(crear_participante(
                    r["tipo"], r["nombre"], r["dni"], r["edad"], r["extra"],
                    r["taller"], r["telefono"], r["id"]))
            except (KeyError, ValidacionError):
                omitidos += 1
        if self.participantes:
            self.siguiente_id = max(self.siguiente_id,
                                    max(p.id for p in self.participantes) + 1)
        if omitidos:
            self.aviso_carga = f"Se omitieron {omitidos} registro(s) inválidos del archivo."

    def guardar(self):
        contenido = {"siguiente_id": self.siguiente_id,
                     "participantes": [p.a_dict() for p in self.participantes]}
        temporal = self.archivo + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(contenido, f, ensure_ascii=False, indent=2)
        os.replace(temporal, self.archivo)

    # --- CRUD
    def _dni_repetido(self, dni, ignorar_id=None):
        return any(p.dni == dni and p.id != ignorar_id for p in self.participantes)

    def agregar(self, p):
        if self._dni_repetido(p.dni):
            raise ValidacionError("Ya existe una inscripción con ese DNI.")
        p.id = self.siguiente_id
        self.siguiente_id += 1
        self.participantes.append(p)
        self.guardar()

    def actualizar(self, p):
        if self._dni_repetido(p.dni, p.id):
            raise ValidacionError("Ya existe otra inscripción con ese DNI.")
        for i, actual in enumerate(self.participantes):
            if actual.id == p.id:
                self.participantes[i] = p
                self.guardar()
                return
        raise ValidacionError("No se encontró la inscripción a actualizar.")

    def eliminar(self, id_):
        self.participantes = [p for p in self.participantes if p.id != id_]
        self.guardar()

    def obtener(self, id_):
        return next((p for p in self.participantes if p.id == id_), None)

    # --- consultas
    def filtrar(self, texto="", tipo="Todos"):
        q = texto.strip().lower()
        return [p for p in self.participantes
                if (tipo == "Todos" or p.TIPO == tipo)
                and (q in p.nombre.lower() or q in p.dni)]

    def buscar(self, campo, texto):
        atributo = {"Nombre": "nombre", "DNI": "dni", "Taller": "taller"}[campo]
        t = texto.strip().lower()
        return [p for p in self.participantes if t in str(getattr(p, atributo)).lower()]

    @staticmethod
    def recaudacion(lista):
        return sum(p.costo() for p in lista)
