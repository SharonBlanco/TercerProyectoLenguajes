import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font as tkfont
from pyswip import Prolog
import threading

class MenuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🍽️ Sistema Inteligente de Menús")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        self.setup_styles()
        
        # Inicializar Prolog
        self.prolog = Prolog()
        try:
            self.prolog.consult("LenguajesProyecto3.pl")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el archivo Prolog: {e}")
            return
        
        # Variables
        self.ingredientes_disponibles = []
        self.menus_generados = []
        self.filtros = {}
        self.favoritos_guardados = 0
        self.menus_rechazados = 0
        self.datos_cargados = False
        self.auto_refresh_job = None

        # Crear interfaz
        self.crear_interfaz()
        
        # CARGAR TODO AUTOMÁTICAMENTE AL INICIAR
        self.root.after(500, self.cargar_inicial)

    def _crear_chip(self, parent, title, value):
        """Crea un pequeño indicador para el hero."""
        wrapper = tk.Frame(parent, bg=self.palette['primary'])
        wrapper.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(wrapper, text=title, bg=self.palette['primary'], fg='#b8d8e3',
                 font=self.fonts['small']).pack(anchor='w')
        value_label = tk.Label(wrapper, text=value, bg=self.palette['primary'], fg='white',
                               font=('Segoe UI', 14, 'bold'))
        value_label.pack(anchor='w')
        return value_label

    def _construir_resumen_filtros(self):
        if not self.filtros:
            return ""

        partes = []

        min_def = self.filtros.get('min_definido', True)
        max_def = self.filtros.get('max_definido', True)
        min_cal = self.filtros.get('min_cal', 0)
        max_cal = self.filtros.get('max_cal', 0)

        if min_def and max_def:
            partes.append(f"🔥 {min_cal} - {max_cal} kcal")
        elif min_def:
            partes.append(f"🔥 desde {min_cal} kcal")
        elif max_def:
            partes.append(f"🔥 hasta {max_cal} kcal")
        else:
            partes.append("🔥 calorías libres")

        partes.append("🍰 con postre" if self.filtros['con_postre'] else "🍰 sin postre")

        if self.filtros['vegetariano']:
            partes.append("🌱 menú vegetariano")
        elif self.filtros['carne_pref'] and self.filtros['carne_pref'] != 'none':
            partes.append(f"🥩 preferencia: {self.filtros['carne_pref']}")

        if self.filtros['requeridos_list']:
            requeridos = [self._ensure_text(x) for x in self.filtros['requeridos_list']]
            partes.append("✅ incluye: " + ', '.join(requeridos))
        if self.filtros['prohibidos_list']:
            prohibidos = [self._ensure_text(x) for x in self.filtros['prohibidos_list']]
            partes.append("🚫 sin: " + ', '.join(prohibidos))

        return " | ".join(partes)

    def _format_atom_for_query(self, value):
        if value is None:
            return 'none'
        if isinstance(value, bytes):
            value = value.decode('utf-8')
        if value is None:
            return 'none'
        value = value.strip()
        if not value or value.lower() == 'none':
            return 'none'
        atom = value.replace('"', '\\"')
        return f'"{atom}"'

    def _format_list_for_query(self, items):
        if not items:
            return '[]'
        formatted = []
        for item in items:
            if isinstance(item, bytes):
                atom = item.decode('utf-8')
            else:
                atom = str(item)
            atom = atom.strip()
            if not atom:
                continue
            if atom.lower() == 'none':
                formatted.append('none')
            else:
                atom = atom.replace('"', '\\"')
                formatted.append(f'"{atom}"')
        if not formatted:
            return '[]'
        return '[' + ', '.join(formatted) + ']'

    def _ensure_text(self, value):
        if isinstance(value, bytes):
            return value.decode('utf-8')
        return str(value)

    def _parse_calorie(self, var, fallback, *, is_max=False):
        """Devuelve un número de calorías y si el usuario lo definió explícitamente."""
        raw = var.get().strip()
        if not raw:
            return ((10000 if is_max else 0), False)
        try:
            value = max(0, int(raw))
            return (value, True)
        except ValueError:
            var.set(str(fallback))
            return (fallback, True)

    def _cancel_auto_refresh(self):
        if self.auto_refresh_job is not None:
            self.root.after_cancel(self.auto_refresh_job)
            self.auto_refresh_job = None

    def schedule_generar_menus(self):
        if not self.datos_cargados:
            return
        self._cancel_auto_refresh()
        self.auto_refresh_job = self.root.after(400, self.generar_menus)

    def on_filter_change(self, *_):
        self.schedule_generar_menus()

    def _post_generacion(self, total):
        self.btn_generar.state(['!disabled'])
        resumen = self._construir_resumen_filtros()
        if resumen:
            self.summary_text.set(resumen)
        else:
            self.summary_text.set("Filtros básicos aplicados. Ajusta parámetros si buscas algo más específico.")

        if total:
            self.results_info.config(text=f"Mostrando {total} menús que cumplen tus preferencias actuales.")
            self.status_label.config(text="Sugerencias listas. Revisa las tarjetas y selecciona tus favoritas.")
        else:
            self.results_info.config(text="No se encontraron combinaciones. Relaja restricciones o cambia los ingredientes clave.")
            self.status_label.config(text="Sin resultados. Ajusta filtros y vuelve a intentarlo.")

    def _marcar_datos_cargados(self):
        self.datos_cargados = True
        self.schedule_generar_menus()

    def _registrar_favorito(self):
        self.favoritos_guardados += 1
        self.stat_favoritos.config(text=f"{self.favoritos_guardados} guardados")
        self.status_label.config(text="Menú guardado como favorito. El sistema aprende de tus decisiones.")

    def _registrar_rechazo(self):
        self.menus_rechazados += 1
        self.stat_rechazados.config(text=f"{self.menus_rechazados} ajustes")
        self.status_label.config(text="Preferencia registrada. Ajustando futuras recomendaciones.")

    def setup_styles(self):
        """Define una paleta y estilos consistentes para toda la app."""
        self.palette = {
            'bg': '#f5f7fa',
            'primary': '#1e3d59',
            'primary_dark': '#162c40',
            'accent': '#00a896',
            'accent_alt': '#02c39a',
            'danger': '#e63946',
            'warning': '#f4a261',
            'text': '#2f3e46',
            'muted': '#8795a1'
        }

        self.root.configure(bg=self.palette['bg'])

        # Fuente base y variaciones para reutilizar
        self.fonts = {
            'title': tkfont.Font(family='Segoe UI', size=24, weight='bold'),
            'subtitle': tkfont.Font(family='Segoe UI', size=14, weight='bold'),
            'body': tkfont.Font(family='Segoe UI', size=11),
            'small': tkfont.Font(family='Segoe UI', size=9)
        }

        style = ttk.Style()
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass

        style.configure('TFrame', background=self.palette['bg'])
        style.configure('Card.TFrame', background='white', relief='ridge', borderwidth=1)
        style.configure('Glass.TFrame', background='white', borderwidth=0)
        style.configure('Accent.TButton', font=('Segoe UI', 11, 'bold'),
                        padding=10, foreground='white', background=self.palette['accent'])
        style.map('Accent.TButton', background=[('active', self.palette['accent_alt'])])
        style.configure('Danger.TButton', font=('Segoe UI', 11, 'bold'), padding=10,
                        foreground='white', background=self.palette['danger'])
        style.map('Danger.TButton', background=[('active', '#c92c3a')])
        style.configure('Secondary.TButton', font=('Segoe UI', 10), padding=8,
                        background=self.palette['primary'], foreground='white')
        style.map('Secondary.TButton', background=[('active', self.palette['primary_dark'])])
        style.configure('Title.TLabel', font=self.fonts['subtitle'],
                        background='white', foreground=self.palette['primary'])
        style.configure('Muted.TLabel', font=self.fonts['small'],
                        foreground=self.palette['muted'], background='white')
        style.configure('Badge.TLabel', font=('Segoe UI', 9, 'bold'), padding=4,
                        background=self.palette['accent'], foreground='white')
        style.configure('Hero.TLabel', font=('Segoe UI', 20, 'bold'),
                        background=self.palette['primary'], foreground='white')
        style.configure('HeroSubtitle.TLabel', font=('Segoe UI', 11),
                        background=self.palette['primary'], foreground='#dceef2')
        style.configure('TNotebook', background=self.palette['bg'])
        style.configure('TNotebook.Tab', font=('Segoe UI', 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', 'white')])

    def crear_interfaz(self):
        # ===== HERO SUPERIOR =====
        hero = tk.Frame(self.root, bg=self.palette['primary'])
        hero.pack(fill=tk.X, side=tk.TOP)

        hero_inner = tk.Frame(hero, bg=self.palette['primary'])
        hero_inner.pack(fill=tk.BOTH, expand=True, padx=40, pady=24)

        tk.Label(hero_inner, text="🍽️ Sistema Inteligente de Menús", font=self.fonts['title'],
                 bg=self.palette['primary'], fg='white').pack(anchor=tk.W)
        tk.Label(hero_inner,
                 text="Configura tus preferencias alimenticias y obtén combinaciones equilibradas al instante.",
                 font=self.fonts['body'], bg=self.palette['primary'], fg='#d8ecf3', wraplength=640
                 ).pack(anchor=tk.W, pady=(8, 0))

        stats_container = tk.Frame(hero_inner, bg=self.palette['primary'])
        stats_container.pack(anchor=tk.W, pady=(15, 0))

        self.stat_ingredientes = self._crear_chip(stats_container, "🥕 Ingredientes", "0 disponibles")
        self.stat_favoritos = self._crear_chip(stats_container, "⭐ Favoritos", "0 guardados")
        self.stat_rechazados = self._crear_chip(stats_container, "⚡ Aprendizaje", "0 ajustes")

        # ===== CONTENEDOR PRINCIPAL =====
        main_container = ttk.Frame(self.root, padding=0)
        main_container.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
        main_container.columnconfigure(0, weight=0)
        main_container.columnconfigure(1, weight=1)
        main_container.rowconfigure(0, weight=1)

        # ===== PANEL IZQUIERDO =====
        sidebar = ttk.Frame(main_container, style='Glass.TFrame', padding=(20, 20))
        sidebar.grid(row=0, column=0, sticky='nsew', padx=(0, 25))
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(3, weight=1)

        ttk.Label(sidebar, text="⚙️ Configuración", style='Title.TLabel').grid(row=0, column=0, sticky='w')

        self.label_estado = ttk.Label(sidebar, text="🔄 Conectando con la base de conocimientos...",
                                      style='Muted.TLabel', wraplength=260)
        self.label_estado.grid(row=1, column=0, sticky='w', pady=(8, 0))

        self.progress = ttk.Progressbar(sidebar, mode='indeterminate')
        self.progress.grid(row=2, column=0, sticky='ew', pady=(10, 0))
        self.progress.start(10)

        self.summary_text = tk.StringVar(value="Personaliza filtros y genera tu primer menú.")
        ttk.Label(sidebar, textvariable=self.summary_text, style='Muted.TLabel', wraplength=260,
                  justify='left').grid(row=3, column=0, sticky='nwe', pady=(12, 6))

        filters_notebook = ttk.Notebook(sidebar)
        filters_notebook.grid(row=4, column=0, sticky='nsew', pady=(5, 15))

        tab_filtros = ttk.Frame(filters_notebook, style='Glass.TFrame', padding=5)
        tab_filtros.columnconfigure(0, weight=1)
        filters_notebook.add(tab_filtros, text="Preferencias")

        tab_ingredientes = ttk.Frame(filters_notebook, style='Glass.TFrame', padding=5)
        tab_ingredientes.columnconfigure(0, weight=1)
        tab_ingredientes.rowconfigure(2, weight=1)
        filters_notebook.add(tab_ingredientes, text="Ingredientes")

        # === CALORÍAS ===
        cal_frame = ttk.LabelFrame(tab_filtros, text="🔥 Rango de calorías")
        cal_frame.grid(row=0, column=0, sticky='ew', padx=5, pady=5)
        cal_frame.columnconfigure((0, 1), weight=1)

        ttk.Label(cal_frame, text="Mínimas", style='Muted.TLabel').grid(row=0, column=0, sticky='w', padx=5, pady=(5, 2))
        ttk.Label(cal_frame, text="Máximas", style='Muted.TLabel').grid(row=0, column=1, sticky='w', padx=5, pady=(5, 2))

        self.min_cal_var = tk.StringVar(value="500")
        self.max_cal_var = tk.StringVar(value="1200")

        self.min_cal = ttk.Spinbox(cal_frame, from_=0, to=3000, increment=50, width=8,
                                    textvariable=self.min_cal_var)
        self.min_cal.grid(row=1, column=0, padx=5, pady=(0, 8), sticky='ew')

        self.max_cal = ttk.Spinbox(cal_frame, from_=0, to=3000, increment=50, width=8,
                                    textvariable=self.max_cal_var)
        self.max_cal.grid(row=1, column=1, padx=5, pady=(0, 8), sticky='ew')

        self.min_cal_var.trace_add('write', lambda *_: self.on_filter_change())
        self.max_cal_var.trace_add('write', lambda *_: self.on_filter_change())

        # === PREFERENCIAS ===
        pref_frame = ttk.LabelFrame(tab_filtros, text="🥗 Estilo de menú")
        pref_frame.grid(row=1, column=0, sticky='ew', padx=5, pady=5)
        pref_frame.columnconfigure(0, weight=1)

        self.vegetariano = tk.BooleanVar()
        ttk.Checkbutton(pref_frame, text="🌱 Solo opciones vegetarianas",
                        variable=self.vegetariano, command=self.toggle_vegetariano).grid(
            row=0, column=0, sticky='w', pady=(4, 2))

        self.con_postre = tk.BooleanVar(value=True)
        ttk.Checkbutton(pref_frame, text="🍰 Incluir postre",
                        variable=self.con_postre, command=self.on_filter_change).grid(row=1, column=0, sticky='w', pady=2)

        self.carne_frame = ttk.Frame(pref_frame)
        self.carne_frame.grid(row=2, column=0, sticky='ew', pady=(8, 0))
        ttk.Label(self.carne_frame, text="Proteína favorita", style='Muted.TLabel').pack(anchor='w')
        self.carne_pref = ttk.Combobox(self.carne_frame, values=["none"], state='readonly')
        self.carne_pref.set("none")
        self.carne_pref.pack(fill=tk.X, pady=(4, 0))
        self.carne_pref.bind('<<ComboboxSelected>>', lambda *_: self.on_filter_change())

        # === RESUMEN RÁPIDO ===
        insights_frame = ttk.LabelFrame(tab_filtros, text="🧠 Recomendaciones")
        insights_frame.grid(row=2, column=0, sticky='ew', padx=5, pady=5)
        ttk.Label(insights_frame,
                  text="Define ingredientes clave para guiar al sistema y evita aquellos que no te gustan.",
                  style='Muted.TLabel', wraplength=240, justify='left').pack(fill=tk.X, padx=5, pady=5)

        # === INGREDIENTES TAB ===
        ttk.Label(tab_ingredientes, text="🍳 Ingredientes disponibles", style='Title.TLabel').grid(
            row=0, column=0, sticky='w', pady=(0, 6), padx=5)

        search_frame = ttk.Frame(tab_ingredientes, style='Glass.TFrame')
        search_frame.grid(row=1, column=0, sticky='ew', padx=5)
        search_frame.columnconfigure(1, weight=1)

        tk.Label(search_frame, text="🔍", font=('Segoe UI', 12), bg='white').grid(row=0, column=0, padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.grid(row=0, column=1, sticky='ew', pady=4)
        self.search_var.trace_add('write', lambda *_: self.actualizar_listboxes())

        ing_frame = ttk.Frame(tab_ingredientes, style='Glass.TFrame')
        ing_frame.grid(row=2, column=0, sticky='nsew', padx=5, pady=(6, 0))
        ing_frame.columnconfigure(0, weight=1)
        ing_frame.rowconfigure(0, weight=1)

        canvas = tk.Canvas(ing_frame, bg='white', highlightthickness=0)
        scrollbar = ttk.Scrollbar(ing_frame, orient="vertical", command=canvas.yview)
        self.ingredientes_frame = tk.Frame(canvas, bg='white')

        self.ingredientes_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.ingredientes_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')

        # Diccionarios para guardar las variables de checkboxes
        self.vars_prohibidos = {}
        self.vars_requeridos = {}

        # Botonera
        buttons_frame = ttk.Frame(sidebar, style='Glass.TFrame')
        buttons_frame.grid(row=5, column=0, sticky='ew', pady=(0, 5))
        buttons_frame.columnconfigure(0, weight=1)
        buttons_frame.columnconfigure(1, weight=1)

        self.btn_limpiar = ttk.Button(buttons_frame, text="↺ Limpiar", style='Secondary.TButton',
                                      command=self.reset_filters)
        self.btn_limpiar.grid(row=0, column=0, sticky='ew', padx=(0, 6))

        self.btn_generar = ttk.Button(buttons_frame, text="🎲 Generar menús", style='Accent.TButton',
                                      command=self.generar_menus)
        self.btn_generar.grid(row=0, column=1, sticky='ew')

        # ===== PANEL DERECHO =====
        right_panel = ttk.Frame(main_container, style='Card.TFrame', padding=(25, 25))
        right_panel.grid(row=0, column=1, sticky='nsew')
        right_panel.columnconfigure(0, weight=1)
        right_panel.rowconfigure(2, weight=1)

        ttk.Label(right_panel, text="🍽️ Menús sugeridos", style='Title.TLabel').grid(
            row=0, column=0, sticky='w')
        self.results_info = ttk.Label(right_panel,
                                      text="Aún no hay resultados. Genera un menú cuando estés listo.",
                                      style='Muted.TLabel', wraplength=540, justify='left')
        self.results_info.grid(row=1, column=0, sticky='w', pady=(6, 10))

        canvas_frame = ttk.Frame(right_panel, style='Glass.TFrame')
        canvas_frame.grid(row=2, column=0, sticky='nsew')
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)

        self.menus_canvas = tk.Canvas(canvas_frame, bg=self.palette['bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.menus_canvas.yview)
        self.menus_frame = tk.Frame(self.menus_canvas, bg=self.palette['bg'])

        self.menus_frame.bind(
            "<Configure>",
            lambda e: self.menus_canvas.configure(scrollregion=self.menus_canvas.bbox("all"))
        )

        self.menus_canvas.create_window((0, 0), window=self.menus_frame, anchor="nw")
        self.menus_canvas.configure(yscrollcommand=scrollbar.set)

        self.menus_canvas.grid(row=0, column=0, sticky='nsew')
        scrollbar.grid(row=0, column=1, sticky='ns')

        self.mensaje_inicial = tk.Label(
            self.menus_frame,
            text="👈 Ajusta tus filtros y pulsa en Generar para descubrir nuevas combinaciones",
            font=self.fonts['body'], bg=self.palette['bg'], fg=self.palette['muted'], wraplength=420
        )
        self.mensaje_inicial.pack(pady=120)

        # Status bar inferior
        status_bar = tk.Frame(self.root, bg=self.palette['primary_dark'])
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_label = tk.Label(status_bar, text="Listo para personalizar tu experiencia culinaria",
                                     bg=self.palette['primary_dark'], fg='white',
                                     font=self.fonts['small'], anchor='w')
        self.status_label.pack(fill=tk.X, padx=20, pady=6)
        
    def cargar_inicial(self):
        """Carga automática de datos al iniciar"""
        def task():
            try:
                self.root.after(0, lambda: self.progress.start(10))
                # Cargar datos desde Firebase
                list(self.prolog.query("cargar_todo"))
                
                # Cargar lista de carnes
                carnes = ["none"]
                for result in self.prolog.query("carne(Nombre, _)"):
                    carnes.append(self._ensure_text(result['Nombre']))
                self.root.after(0, lambda: self.carne_pref.config(values=carnes))
                
                # Cargar ingredientes
                ingredientes = set()
                
                for result in self.prolog.query("postre(_, _, Ingredientes)"):
                    if 'Ingredientes' in result:
                        ings = result['Ingredientes']
                        if isinstance(ings, list):
                            ingredientes.update(self._ensure_text(ing) for ing in ings)
                
                for result in self.prolog.query("entrada(_, _, Ingredientes)"):
                    if 'Ingredientes' in result:
                        ings = result['Ingredientes']
                        if isinstance(ings, list):
                            ingredientes.update(self._ensure_text(ing) for ing in ings)
                
                self.ingredientes_disponibles = sorted(list(ingredientes))
                
                # Actualizar UI
                self.root.after(0, self.actualizar_listboxes)
                self.root.after(0, lambda: self.label_estado.config(
                    text=f"✅ {len(self.ingredientes_disponibles)} ingredientes listos para usar",
                    foreground=self.palette['accent']))
                self.root.after(0, lambda: self.stat_ingredientes.config(
                    text=f"{len(self.ingredientes_disponibles)} disponibles"))
                self.root.after(0, lambda: self.progress.stop())
                self.root.after(0, lambda: self.summary_text.set(
                    "Selecciona ingredientes clave o genera un menú con tus parámetros actuales."))
                self.root.after(0, lambda: self.status_label.config(
                    text="Datos cargados correctamente desde la base de conocimientos"))
                self.root.after(0, self._marcar_datos_cargados)

            except Exception as e:
                self.root.after(0, lambda: self.label_estado.config(
                    text=f"❌ Error al cargar datos", foreground=self.palette['danger']))
                self.root.after(0, lambda: self.progress.stop())
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Error: {err}"))

        threading.Thread(target=task, daemon=True).start()
    
    def toggle_vegetariano(self):
        if self.vegetariano.get():
            self.carne_frame.grid_remove()
        else:
            self.carne_frame.grid()
        self.on_filter_change()
    
    def cargar_datos(self):
        """Método manual de recarga (ya no se usa pero se mantiene por compatibilidad)"""
        self.cargar_inicial()

    def reset_filters(self):
        """Restablece filtros y selección de ingredientes a los valores iniciales."""
        try:
            self.min_cal_var.set("500")
            self.max_cal_var.set("1200")
        except tk.TclError:
            pass

        self.vegetariano.set(False)
        self.carne_frame.grid()
        self.con_postre.set(True)

        if hasattr(self, 'carne_pref'):
            try:
                self.carne_pref.set("none")
            except tk.TclError:
                pass

        for var in self.vars_prohibidos.values():
            var.set(False)
        for var in self.vars_requeridos.values():
            var.set(False)

        if hasattr(self, 'search_var'):
            self.search_var.set('')
        else:
            self.actualizar_listboxes()

        self.summary_text.set("Filtros reiniciados. ¡Listo para generar nuevas ideas!")
        self.status_label.config(text="Filtros restablecidos a valores recomendados")
        self.results_info.config(text="Filtros reiniciados. Genera un menú cuando estés listo.")
        self.on_filter_change()

    def cargar_ingredientes(self):
        def task():
            try:
                ingredientes = set()
                
                # Cargar desde postres
                for result in self.prolog.query("postre(_, _, Ingredientes)"):
                    if 'Ingredientes' in result:
                        ings = result['Ingredientes']
                        if isinstance(ings, list):
                            ingredientes.update(ings)
                
                # Cargar desde entradas
                for result in self.prolog.query("entrada(_, _, Ingredientes)"):
                    if 'Ingredientes' in result:
                        ings = result['Ingredientes']
                        if isinstance(ings, list):
                            ingredientes.update(ings)
                
                self.ingredientes_disponibles = sorted(list(ingredientes))
                
                # Actualizar listboxes
                self.root.after(0, self.actualizar_listboxes)
                self.root.after(0, lambda: messagebox.showinfo("Éxito", 
                    f"✅ {len(self.ingredientes_disponibles)} ingredientes cargados"))
                
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Error: {err}"))
        
        threading.Thread(target=task, daemon=True).start()
    
    def actualizar_listboxes(self):
        # Limpiar frame
        for widget in self.ingredientes_frame.winfo_children():
            widget.destroy()

        prev_prohibidos = {ing: var.get() for ing, var in self.vars_prohibidos.items()}
        prev_requeridos = {ing: var.get() for ing, var in self.vars_requeridos.items()}

        self.vars_prohibidos = {}
        self.vars_requeridos = {}

        filtro = ''
        if hasattr(self, 'search_var'):
            filtro = self.search_var.get().strip().lower()

        header = tk.Frame(self.ingredientes_frame, bg='white')
        header.pack(fill=tk.X, pady=5)

        tk.Label(header, text="Ingrediente", bg='white', fg=self.palette['text'],
                 font=('Segoe UI', 10, 'bold'), width=18, anchor=tk.W).grid(row=0, column=0, padx=8)
        tk.Label(header, text="Evitar", bg='white', fg=self.palette['muted'],
                 font=('Segoe UI', 9, 'bold'), width=6).grid(row=0, column=1)
        tk.Label(header, text="Priorizar", bg='white', fg=self.palette['muted'],
                 font=('Segoe UI', 9, 'bold'), width=7).grid(row=0, column=2)

        ttk.Separator(self.ingredientes_frame, orient='horizontal').pack(fill=tk.X, pady=4)

        visibles = 0
        for ingrediente in self.ingredientes_disponibles:
            seleccionado = prev_prohibidos.get(ingrediente, False) or prev_requeridos.get(ingrediente, False)
            if filtro and filtro not in ingrediente.lower() and not seleccionado:
                continue

            row_frame = tk.Frame(self.ingredientes_frame, bg='white')
            row_frame.pack(fill=tk.X, pady=1)

            tk.Label(row_frame, text=ingrediente, bg='white', fg=self.palette['text'], anchor=tk.W,
                     font=self.fonts['body']).grid(row=0, column=0, padx=8, sticky=tk.W)

            var_prohibido = tk.BooleanVar(value=prev_prohibidos.get(ingrediente, False))
            self.vars_prohibidos[ingrediente] = var_prohibido
            tk.Checkbutton(row_frame, variable=var_prohibido, bg='white', activebackground='white',
                           command=lambda ing=ingrediente: self.check_prohibido(ing)).grid(row=0, column=1)

            var_requerido = tk.BooleanVar(value=prev_requeridos.get(ingrediente, False))
            self.vars_requeridos[ingrediente] = var_requerido
            tk.Checkbutton(row_frame, variable=var_requerido, bg='white', activebackground='white',
                           command=lambda ing=ingrediente: self.check_requerido(ing)).grid(row=0, column=2)
            visibles += 1

        if visibles == 0:
            tk.Label(self.ingredientes_frame,
                     text="Sin coincidencias. Intenta con otro término o limpia el buscador.",
                     bg='white', fg=self.palette['muted'], font=self.fonts['body'], wraplength=240,
                     justify='left').pack(pady=20)
    
    def check_prohibido(self, ingrediente):
        """Si se marca como prohibido, desmarcar requerido"""
        if self.vars_prohibidos[ingrediente].get():
            self.vars_requeridos[ingrediente].set(False)
        self.on_filter_change()

    def check_requerido(self, ingrediente):
        """Si se marca como requerido, desmarcar prohibido"""
        if self.vars_requeridos[ingrediente].get():
            self.vars_prohibidos[ingrediente].set(False)
        self.on_filter_change()
    
    def generar_menus(self):
        self._cancel_auto_refresh()
        # Obtener valores
        min_cal, min_def = self._parse_calorie(self.min_cal_var, 500, is_max=False)
        max_cal, max_def = self._parse_calorie(self.max_cal_var, 1200, is_max=True)

        if min_cal > max_cal:
            min_cal, max_cal = max_cal, min_cal
            if min_def or max_def:
                self.min_cal_var.set(str(min_cal))
                self.max_cal_var.set(str(max_cal))
        
        # Obtener ingredientes marcados
        prohibidos = [self._ensure_text(ing) for ing, var in self.vars_prohibidos.items() if var.get()]
        requeridos = [self._ensure_text(ing) for ing, var in self.vars_requeridos.items() if var.get()]
        
        con_postre = self.con_postre.get()
        vegetariano = self.vegetariano.get()
        carne_pref = self.carne_pref.get()

        prohibidos_query = self._format_list_for_query(prohibidos)
        requeridos_query = self._format_list_for_query(requeridos)
        carne_pref_query = self._format_atom_for_query(carne_pref)

        # Guardar filtros
        self.filtros = {
            'prohibidos': prohibidos_query,
            'requeridos': requeridos_query,
            'con_postre': con_postre,
            'carne_pref': carne_pref,
            'carne_pref_query': carne_pref_query,
            'vegetariano': vegetariano,
            'min_cal': min_cal,
            'max_cal': max_cal,
            'min_definido': min_def,
            'max_definido': max_def,
            'prohibidos_list': prohibidos,
            'requeridos_list': requeridos
        }

        self.summary_text.set("Generando propuestas personalizadas, por favor espera...")
        self.status_label.config(text="Buscando combinaciones que respeten tus preferencias")
        self.results_info.config(text="Procesando filtros y consultando la base de recetas...")
        self.btn_generar.state(['disabled'])
        
        def task():
            try:
                # Query Prolog
                query = f"""obtener_comidas_con_aprendizaje({max_cal}, {min_cal}, 
                           {self.filtros['prohibidos']}, {self.filtros['requeridos']}, 
                           {str(con_postre).lower()}, {carne_pref_query}, {str(vegetariano).lower()})"""
                
                list(self.prolog.query(query))
                
                # Obtener menús generados
                menus = []
                for result in self.prolog.query("comida_completa(E, Cb, Cn, V, P, T)"):
                    menus.append({
                        'entrada': result['E'].decode('utf-8') if isinstance(result['E'], bytes) else result['E'],
                        'carbohidrato': result['Cb'].decode('utf-8') if isinstance(result['Cb'], bytes) else result['Cb'],
                        'carne': result['Cn'].decode('utf-8') if isinstance(result['Cn'], bytes) else result['Cn'],
                        'vegetal': result['V'].decode('utf-8') if isinstance(result['V'], bytes) else result['V'],
                        'postre': result['P'].decode('utf-8') if isinstance(result['P'], bytes) else result['P'],
                        'calorias': result['T']
                    })
                
                self.menus_generados = menus
                self.root.after(0, self.mostrar_menus)
                self.root.after(0, lambda: self._post_generacion(len(menus)))
                
            except Exception as e:
                self.root.after(0, lambda: self.btn_generar.state(['!disabled']))
                self.root.after(0, lambda: self.status_label.config(
                    text="No fue posible generar menús. Revisa la consola para más detalles."))
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Error al generar: {err}"))

        threading.Thread(target=task, daemon=True).start()
    
    def mostrar_menus(self):
        # Limpiar frame
        for widget in self.menus_frame.winfo_children():
            widget.destroy()
        
        if not self.menus_generados:
            tk.Label(self.menus_frame,
                     text="❌ No encontramos combinaciones con los filtros establecidos."
                          "\nAmplía tus opciones o ajusta calorías e ingredientes.",
                     font=self.fonts['body'], bg=self.palette['bg'], fg=self.palette['danger'],
                     wraplength=420, justify='center').pack(pady=120)
            self.btn_generar.state(['!disabled'])
            return
        
        # Mostrar cada menú
        for i, menu in enumerate(self.menus_generados, 1):
            card = ttk.Frame(self.menus_frame, style='Card.TFrame', padding=(20, 18))
            card.pack(fill=tk.X, padx=10, pady=12)

            header = tk.Frame(card, bg=self.palette['primary'], highlightthickness=0)
            header.pack(fill=tk.X, pady=(0, 18))
            header.columnconfigure(0, weight=1)
            header.columnconfigure(1, weight=0)

            ttk.Label(header, text=f"Menú #{i}", style='HeroSubtitle.TLabel').grid(row=0, column=0, sticky='w', padx=18, pady=10)
            tk.Label(header, text=f"{menu['calorias']} kcal", bg=self.palette['primary'], fg='white',
                     font=('Segoe UI', 12, 'bold')).grid(row=0, column=1, sticky='e', padx=18)

            content = ttk.Frame(card, style='Glass.TFrame')
            content.pack(fill=tk.X)

            items = [
                ("🥗 Entrada", menu['entrada']),
                ("🍚 Carbohidrato", menu['carbohidrato']),
                ("🥩 Proteína", menu['carne']),
                ("🥦 Vegetal", menu['vegetal']),
                ("🍰 Postre", menu['postre'])
            ]

            for idx, (label, value) in enumerate(items):
                row = ttk.Frame(content, style='Glass.TFrame')
                row.pack(fill=tk.X, pady=2)
                ttk.Label(row, text=label, style='Title.TLabel').pack(side=tk.LEFT, padx=(0, 12))
                ttk.Label(row, text=value, style='Muted.TLabel', wraplength=340, justify='left').pack(side=tk.LEFT)

            tags_frame = ttk.Frame(card, style='Glass.TFrame')
            tags_frame.pack(fill=tk.X, pady=(12, 0))

            ttk.Label(tags_frame, text="✅ Cumple tus filtros", style='Badge.TLabel').pack(side=tk.LEFT, padx=(0, 8))
            if self.filtros.get('vegetariano'):
                ttk.Label(tags_frame, text="🌱 Vegetariano", style='Badge.TLabel').pack(side=tk.LEFT, padx=4)
            if self.filtros.get('con_postre'):
                ttk.Label(tags_frame, text="🍰 Con postre", style='Badge.TLabel').pack(side=tk.LEFT, padx=4)

            btn_frame = ttk.Frame(card, style='Glass.TFrame')
            btn_frame.pack(fill=tk.X, pady=(16, 0))
            btn_frame.columnconfigure(0, weight=1)
            btn_frame.columnconfigure(1, weight=1)

            ttk.Button(btn_frame, text="✅ Me gusta", style='Accent.TButton',
                       command=lambda m=menu: self.aceptar_menu(m)).grid(row=0, column=0, sticky='ew', padx=(0, 8))
            ttk.Button(btn_frame, text="❌ No me gusta", style='Danger.TButton',
                       command=lambda m=menu: self.rechazar_menu(m)).grid(row=0, column=1, sticky='ew', padx=(8, 0))
    
    def aceptar_menu(self, menu):
        def task():
            try:
                entrada = self._format_atom_for_query(menu['entrada'])
                carbo = self._format_atom_for_query(menu['carbohidrato'])
                carne = self._format_atom_for_query(menu['carne'])
                vegetal = self._format_atom_for_query(menu['vegetal'])
                postre = self._format_atom_for_query(menu['postre'])
                calorias = menu['calorias']

                query = (
                    f"aceptar_menu({entrada}, {carbo}, {carne}, {vegetal}, {postre}, {calorias}, "
                    f"{self.filtros['prohibidos']}, {self.filtros['requeridos']}, "
                    f"{'true' if self.filtros['con_postre'] else 'false'}, "
                    f"{self.filtros['carne_pref_query']}, {'true' if self.filtros['vegetariano'] else 'false'})"
                )

                list(self.prolog.query(query))

                self.root.after(0, lambda: messagebox.showinfo("Éxito", "✅ Menú guardado como favorito"))
                self.root.after(0, self._registrar_favorito)
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Error: {err}"))

        threading.Thread(target=task, daemon=True).start()

    def rechazar_menu(self, menu):
        def task():
            try:
                entrada = self._format_atom_for_query(menu['entrada'])
                carbo = self._format_atom_for_query(menu['carbohidrato'])
                carne = self._format_atom_for_query(menu['carne'])
                vegetal = self._format_atom_for_query(menu['vegetal'])
                postre = self._format_atom_for_query(menu['postre'])
                calorias = menu['calorias']

                query = (
                    f"rechazar_menu({entrada}, {carbo}, {carne}, {vegetal}, {postre}, {calorias}, "
                    f"{self.filtros['prohibidos']}, {self.filtros['requeridos']}, "
                    f"{'true' if self.filtros['con_postre'] else 'false'}, "
                    f"{self.filtros['carne_pref_query']}, {'true' if self.filtros['vegetariano'] else 'false'})"
                )

                list(self.prolog.query(query))

                self.root.after(0, lambda: messagebox.showwarning("Rechazado", "❌ Menú marcado como no deseado"))
                self.root.after(0, self._registrar_rechazo)
                # Regenerar
                self.root.after(100, self.generar_menus)
            except Exception as e:
                self.root.after(0, lambda err=e: messagebox.showerror("Error", f"Error: {err}"))

        threading.Thread(target=task, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = MenuApp(root)
    root.mainloop()
