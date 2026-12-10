"""Punto de entrada: conecta el modelo con la vista."""
import tkinter as tk
from tkinter import messagebox

from modelo import (GestorInscripciones, TALLERES, TIPOS,
                    ValidacionError, crear_participante)
from vista import Vista


class Controlador:
    def __init__(self, root):
        self.gestor = GestorInscripciones()
        self.vista = Vista(root, self, TALLERES, list(TIPOS))
        if self.gestor.aviso_carga:
            messagebox.showwarning("Aviso", self.gestor.aviso_carga)

    # --- datos para la vista
    @staticmethod
    def _fila(p):
        return (p.id, p.nombre, p.dni, p.TIPO, p.taller, f"S/ {p.costo():.2f}")

    def listar(self, texto, tipo):
        lista = self.gestor.filtrar(texto, tipo)
        return [self._fila(p) for p in lista], self.gestor.recaudacion(lista)

    def buscar(self, campo, texto):
        return [self._fila(p) for p in self.gestor.buscar(campo, texto)]

    def obtener(self, id_):
        p = self.gestor.obtener(id_)
        if p is None:
            return None
        d = p.a_dict()
        d["edad"] = str(d["edad"])
        return d

    @staticmethod
    def etiqueta_extra(tipo):
        return TIPOS[tipo].ETIQUETA_EXTRA

    @staticmethod
    def costo_de(tipo):
        return TIPOS[tipo].COSTO

    # --- acciones
    def guardar(self, d, id_):
        try:
            p = crear_participante(d["tipo"], d["nombre"], d["dni"], d["edad"],
                                   d["extra"], d["taller"], d["tel"], id_)
            if id_ is None:
                self.gestor.agregar(p)
            else:
                self.gestor.actualizar(p)
        except ValidacionError as e:
            return False, str(e)
        except OSError:
            return False, "No se pudo escribir el archivo de datos."
        return True, "Inscripción guardada."

    def eliminar(self, id_):
        try:
            self.gestor.eliminar(id_)
        except OSError:
            return False, "No se pudo escribir el archivo de datos."
        return True, "Inscripción eliminada."


if __name__ == "__main__":
    root = tk.Tk()
    Controlador(root)
    root.mainloop()
