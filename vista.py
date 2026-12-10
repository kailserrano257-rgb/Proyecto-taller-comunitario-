"""Vista: interfaz tkinter. No conoce las clases del modelo; habla con el controlador."""
import tkinter as tk
from tkinter import ttk, messagebox

COLUMNAS = ("id", "nombre", "dni", "tipo", "taller", "costo")
ANCHOS = (40, 230, 90, 90, 150, 80)


class Vista:
    def __init__(self, root, ctrl, talleres, tipos):
        self.root = root
        self.ctrl = ctrl
        self.talleres = talleres
        self.tipos = tipos
        self.editando = None  # id en edición, o None si es nuevo

        root.title("Taller Comunitario - Inscripciones")
        root.geometry("860x560")
        root.minsize(760, 520)

        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Treeview", rowheight=26)
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        estilo.configure("Titulo.TLabel", font=("Segoe UI", 15, "bold"))
        estilo.configure("Sub.TLabel", foreground="#667570")

        self.nb = ttk.Notebook(root)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab_lista = ttk.Frame(self.nb, padding=14)
        self.tab_form = ttk.Frame(self.nb, padding=14)
        self.tab_buscar = ttk.Frame(self.nb, padding=14)
        self.nb.add(self.tab_lista, text="Participantes")
        self.nb.add(self.tab_form, text="Nueva inscripción")
        self.nb.add(self.tab_buscar, text="Buscar")

        self._crear_listado()
        self._crear_formulario()
        self._crear_busqueda()

        self.abrir_form()
        self.nb.select(self.tab_lista)
        self.refrescar_lista()

    # ------------------------------------------------------------ utilidades
    def _crear_tabla(self, padre, alto):
        tabla = ttk.Treeview(padre, columns=COLUMNAS, show="headings", height=alto)
        for col, ancho in zip(COLUMNAS, ANCHOS):
            tabla.heading(col, text="ID" if col == "id" else col.capitalize())
            tabla.column(col, width=ancho, anchor="w")
        return tabla

    @staticmethod
    def _llenar(tabla, filas):
        tabla.delete(*tabla.get_children())
        for f in filas:
            tabla.insert("", "end", iid=str(f[0]), values=f)

    # --------------------------------------------------------------- listado
    def _crear_listado(self):
        t = self.tab_lista
        ttk.Label(t, text="Participantes inscritos", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(t, text="Selecciona una fila para editar o eliminar. "
                          "Puedes filtrar por nombre o DNI.",
                  style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

        barra = ttk.Frame(t)
        barra.pack(fill="x", pady=(0, 8))
        self.var_q = tk.StringVar()
        self.var_filtro = tk.StringVar(value="Todos")
        ttk.Entry(barra, textvariable=self.var_q).pack(side="left", fill="x", expand=True)
        ttk.Combobox(barra, textvariable=self.var_filtro, values=["Todos"] + self.tipos,
                     state="readonly", width=12).pack(side="left", padx=(8, 0))

        botones = ttk.Frame(t)
        botones.pack(fill="x", pady=(0, 8))
        self.btn_nuevo = ttk.Button(botones, text="+ Nueva inscripción",
                                    command=lambda: self.abrir_form())
        self.btn_editar = ttk.Button(botones, text="Editar", state="disabled",
                                     command=self.editar)
        self.btn_borrar = ttk.Button(botones, text="Eliminar", state="disabled",
                                     command=self.eliminar)
        for b in (self.btn_nuevo, self.btn_editar, self.btn_borrar):
            b.pack(side="left", padx=(0, 8))

        self.tabla_lista = self._crear_tabla(t, 10)
        self.tabla_lista.pack(fill="both", expand=True)
        self.lbl_estado = ttk.Label(t, style="Sub.TLabel")
        self.lbl_estado.pack(anchor="w", pady=(8, 0))

        self.var_q.trace_add("write", self.refrescar_lista)
        self.var_filtro.trace_add("write", self.refrescar_lista)
        self.tabla_lista.bind("<<TreeviewSelect>>", self._al_seleccionar)

    def refrescar_lista(self, *_):
        filas, total = self.ctrl.listar(self.var_q.get(), self.var_filtro.get())
        self._llenar(self.tabla_lista, filas)
        self.lbl_estado.config(
            text=f"{len(filas)} participante(s)  |  Recaudación: S/ {total:.2f}")
        self._al_seleccionar()

    def _al_seleccionar(self, *_):
        estado = "normal" if self.tabla_lista.selection() else "disabled"
        self.btn_editar.config(state=estado)
        self.btn_borrar.config(state=estado)

    def editar(self):
        sel = self.tabla_lista.selection()
        if not sel:
            return
        datos = self.ctrl.obtener(int(sel[0]))
        if datos:
            self.abrir_form(datos)

    def eliminar(self):
        sel = self.tabla_lista.selection()
        if not sel:
            return
        valores = self.tabla_lista.item(sel[0], "values")
        if messagebox.askyesno(
                "Eliminar inscripción",
                f"Se eliminará la inscripción de {valores[1]} ({valores[4]}).\n"
                "Esta acción no se puede deshacer.\n\n¿Deseas continuar?"):
            ok, msg = self.ctrl.eliminar(int(sel[0]))
            if not ok:
                messagebox.showerror("Error", msg)
            self.refrescar_lista()

    # ------------------------------------------------------------ formulario
    def _crear_formulario(self):
        t = self.tab_form
        self.lbl_form = ttk.Label(t, style="Titulo.TLabel")
        self.lbl_form.grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(t, text="Todos los campos son obligatorios.", style="Sub.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 12))

        self.campos = {}
        self.var_tipo = tk.StringVar(value=self.tipos[0])
        self.var_taller = tk.StringVar(value=self.talleres[0])
        self.var_costo = tk.StringVar()
        self.var_extra_txt = tk.StringVar()

        def fila_entry(fila, etiqueta, clave, var_etiqueta=None):
            if var_etiqueta is None:
                ttk.Label(t, text=etiqueta).grid(row=fila, column=0, sticky="w",
                                                 pady=6, padx=(0, 16))
            else:
                ttk.Label(t, textvariable=var_etiqueta).grid(row=fila, column=0,
                                                             sticky="w", pady=6)
            var = tk.StringVar()
            ttk.Entry(t, textvariable=var, width=38).grid(row=fila, column=1, sticky="w")
            self.campos[clave] = var

        fila_entry(2, "Nombre completo", "nombre")
        fila_entry(3, "DNI", "dni")
        fila_entry(4, "Edad", "edad")

        ttk.Label(t, text="Tipo de participante").grid(row=5, column=0, sticky="w", pady=6)
        ttk.Combobox(t, textvariable=self.var_tipo, values=self.tipos, state="readonly",
                     width=35).grid(row=5, column=1, sticky="w")

        fila_entry(6, None, "extra", var_etiqueta=self.var_extra_txt)

        ttk.Label(t, text="Taller").grid(row=7, column=0, sticky="w", pady=6)
        ttk.Combobox(t, textvariable=self.var_taller, values=self.talleres,
                     state="readonly", width=35).grid(row=7, column=1, sticky="w")

        fila_entry(8, "Teléfono", "tel")

        ttk.Label(t, text="Costo a pagar").grid(row=9, column=0, sticky="w", pady=10)
        ttk.Label(t, textvariable=self.var_costo, font=("Segoe UI", 14, "bold"),
                  foreground="#1f6f5c").grid(row=9, column=1, sticky="w")

        self.var_tipo.trace_add("write", self._al_cambiar_tipo)

        fila_btn = ttk.Frame(t)
        fila_btn.grid(row=10, column=0, columnspan=2, sticky="w", pady=(16, 0))
        self.btn_guardar = ttk.Button(fila_btn, command=self.guardar)
        self.btn_guardar.pack(side="left", padx=(0, 8))
        ttk.Button(fila_btn, text="Cancelar", command=self.volver_a_lista).pack(side="left")

    def _al_cambiar_tipo(self, *_):
        tipo = self.var_tipo.get()
        self.var_extra_txt.set(self.ctrl.etiqueta_extra(tipo))
        self.var_costo.set(f"S/ {self.ctrl.costo_de(tipo):.2f}")

    def abrir_form(self, datos=None):
        self.editando = datos["id"] if datos else None
        titulo = "Editar inscripción" if datos else "Nueva inscripción"
        self.lbl_form.config(text=titulo)
        self.btn_guardar.config(text="Guardar cambios" if datos else "Guardar inscripción")
        self.nb.tab(self.tab_form, text=titulo)
        d = datos or {}
        self.campos["nombre"].set(d.get("nombre", ""))
        self.campos["dni"].set(d.get("dni", ""))
        self.campos["edad"].set(d.get("edad", ""))
        self.var_tipo.set(d.get("tipo", self.tipos[0]))
        self.campos["extra"].set(d.get("extra", ""))
        self.var_taller.set(d.get("taller", self.talleres[0]))
        self.campos["tel"].set(d.get("telefono", ""))
        self._al_cambiar_tipo()
        self.nb.select(self.tab_form)

    def guardar(self):
        datos = {k: v.get() for k, v in self.campos.items()}
        datos["tipo"] = self.var_tipo.get()
        datos["taller"] = self.var_taller.get()
        ok, msg = self.ctrl.guardar(datos, self.editando)
        if not ok:
            messagebox.showwarning("Datos no válidos", msg)
            return
        messagebox.showinfo("Listo", msg)
        self.volver_a_lista()

    def volver_a_lista(self):
        self.editando = None
        self.nb.tab(self.tab_form, text="Nueva inscripción")
        self.refrescar_lista()
        self.nb.select(self.tab_lista)

    # ---------------------------------------------------------------- buscar
    def _crear_busqueda(self):
        t = self.tab_buscar
        ttk.Label(t, text="Buscar inscripción", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(t, text="Elige un criterio y escribe lo que buscas.",
                  style="Sub.TLabel").pack(anchor="w", pady=(0, 10))

        fila = ttk.Frame(t)
        fila.pack(fill="x", pady=(0, 8))
        self.var_campo = tk.StringVar(value="Nombre")
        self.var_texto = tk.StringVar()
        ttk.Combobox(fila, textvariable=self.var_campo, values=["Nombre", "DNI", "Taller"],
                     state="readonly", width=10).pack(side="left")
        entrada = ttk.Entry(fila, textvariable=self.var_texto)
        entrada.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(fila, text="Buscar", command=self.buscar).pack(side="left")
        entrada.bind("<Return>", lambda _e: self.buscar())

        self.tabla_buscar = self._crear_tabla(t, 10)
        self.tabla_buscar.pack(fill="both", expand=True)
        self.lbl_res = ttk.Label(t, style="Sub.TLabel")
        self.lbl_res.pack(anchor="w", pady=(8, 0))

    def buscar(self):
        texto = self.var_texto.get().strip()
        if not texto:
            self._llenar(self.tabla_buscar, [])
            self.lbl_res.config(text="Escribe un dato para buscar.")
            return
        filas = self.ctrl.buscar(self.var_campo.get(), texto)
        self._llenar(self.tabla_buscar, filas)
        self.lbl_res.config(text=f"{len(filas)} resultado(s)" if filas
                            else "No se encontró ninguna inscripción con ese dato.")
