import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import re
from collections import defaultdict

# ─── Paleta de cores ──────────────────────────────────────────────────────────
BG        = "#0f1117"
PANEL     = "#1a1d27"
BORDER    = "#2a2d3e"
ACCENT    = "#6c63ff"
ACCENT2   = "#a78bfa"
SUCCESS   = "#22d3a5"
TEXT      = "#e2e8f0"
TEXT_DIM  = "#64748b"
FONT_CODE = ("Cascadia Code", 11) if True else ("Courier New", 11)

def make_font(size=11, weight="normal"):
    for name in ("Cascadia Code", "JetBrains Mono", "Consolas", "Courier New"):
        return (name, size, weight)

# ─── Lógica principal ─────────────────────────────────────────────────────────
def words_to_json(raw_text: str, lang_key: str = "pt") -> str:
    words = [w.strip().upper() for w in raw_text.splitlines() if w.strip()]
    grouped = defaultdict(list)
    for word in words:
        first = word[0] if word else ""
        if first.isalpha():
            grouped[first].append(word)
        else:
            grouped["#"].append(word)

    result = {lang_key: {k: sorted(v) for k, v in sorted(grouped.items())}}
    return json.dumps(result, ensure_ascii=False, indent=2)


# ─── App ──────────────────────────────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Word → JSON Converter")
        self.geometry("1100x700")
        self.minsize(800, 550)
        self.configure(bg=BG)

        self._setup_styles()
        self._build_ui()

    # ── Estilos ttk ──────────────────────────────────────────────────────────
    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame",        background=BG)
        style.configure("Panel.TFrame",  background=PANEL)
        style.configure("TLabel",        background=BG, foreground=TEXT,
                        font=("Segoe UI", 10))
        style.configure("Title.TLabel",  background=BG, foreground=TEXT,
                        font=("Segoe UI", 15, "bold"))
        style.configure("Dim.TLabel",    background=BG, foreground=TEXT_DIM,
                        font=("Segoe UI", 9))
        style.configure("Header.TLabel", background=PANEL, foreground=ACCENT2,
                        font=("Segoe UI", 9, "bold"))

        # Botão primário
        style.configure("Accent.TButton",
                        background=ACCENT, foreground="#fff",
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0, focusthickness=0, relief="flat", padding=(14, 8))
        style.map("Accent.TButton",
                  background=[("active", ACCENT2), ("pressed", "#5548e0")])

        # Botão secundário
        style.configure("Ghost.TButton",
                        background=BORDER, foreground=TEXT,
                        font=("Segoe UI", 10),
                        borderwidth=0, focusthickness=0, relief="flat", padding=(12, 7))
        style.map("Ghost.TButton",
                  background=[("active", "#333654"), ("pressed", BORDER)])

        # Botão sucesso
        style.configure("Success.TButton",
                        background=SUCCESS, foreground="#0f1117",
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0, focusthickness=0, relief="flat", padding=(14, 8))
        style.map("Success.TButton",
                  background=[("active", "#34ebb5"), ("pressed", "#17b88e")])

        style.configure("TEntry",
                        fieldbackground=PANEL, foreground=TEXT,
                        bordercolor=BORDER, lightcolor=BORDER,
                        darkcolor=BORDER, font=("Segoe UI", 10), padding=6)

    # ── Construção da UI ──────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Topo ──
        top = tk.Frame(self, bg=BG, pady=16, padx=20)
        top.pack(fill="x")

        tk.Label(top, text="Word → JSON", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(top, text="  Converta listas de palavras para JSON agrupado por letra",
                 bg=BG, fg=TEXT_DIM, font=("Segoe UI", 10)).pack(side="left", pady=2)

        # ── Barra de configuração ──
        cfg = tk.Frame(self, bg=PANEL, pady=10, padx=20)
        cfg.pack(fill="x")

        tk.Label(cfg, text="Chave do idioma:", bg=PANEL, fg=TEXT_DIM,
                 font=("Segoe UI", 9)).pack(side="left")

        self.lang_var = tk.StringVar(value="pt")
        lang_entry = tk.Entry(cfg, textvariable=self.lang_var, width=6,
                              bg=BORDER, fg=TEXT, insertbackground=TEXT,
                              relief="flat", font=("Segoe UI", 10), bd=4)
        lang_entry.pack(side="left", padx=(6, 20))

        ttk.Button(cfg, text="📂  Importar .txt", style="Ghost.TButton",
                   command=self._import_file).pack(side="left", padx=(0, 8))
        ttk.Button(cfg, text="🗑  Limpar tudo", style="Ghost.TButton",
                   command=self._clear_all).pack(side="left", padx=(0, 8))
        ttk.Button(cfg, text="⚡  Converter", style="Accent.TButton",
                   command=self._convert).pack(side="left", padx=(0, 8))
        ttk.Button(cfg, text="💾  Salvar JSON", style="Success.TButton",
                   command=self._save_json).pack(side="left")

        # ── Status bar ──
        self.status_var = tk.StringVar(value="Pronto.")
        tk.Label(cfg, textvariable=self.status_var, bg=PANEL, fg=TEXT_DIM,
                 font=("Segoe UI", 9)).pack(side="right")

        # ── Painéis lado a lado ──
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=16, pady=(8, 16))
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(1, weight=1)

        # Cabeçalhos
        self._panel_label(main, "📋  PALAVRAS DE ENTRADA", 0)
        self._panel_label(main, "{}  SAÍDA JSON", 1)

        # Editor de entrada
        in_frame = tk.Frame(main, bg=BORDER, bd=1)
        in_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 6))

        self.input_text = self._make_editor(in_frame, "#0f1117")
        self.input_text.pack(fill="both", expand=True, padx=1, pady=1)

        # Editor de saída
        out_frame = tk.Frame(main, bg=BORDER, bd=1)
        out_frame.grid(row=1, column=1, sticky="nsew", padx=(6, 0))

        self.output_text = self._make_editor(out_frame, "#0d1020", readonly=True)
        self.output_text.pack(fill="both", expand=True, padx=1, pady=1)

        # ── Rodapé / estatísticas ──
        footer = tk.Frame(self, bg=BG, padx=20, pady=4)
        footer.pack(fill="x")

        self.stats_var = tk.StringVar(value="")
        tk.Label(footer, textvariable=self.stats_var, bg=BG, fg=TEXT_DIM,
                 font=("Segoe UI", 9)).pack(side="left")

        tk.Label(footer, text="Cole palavras (uma por linha) ou importe um .txt",
                 bg=BG, fg=TEXT_DIM, font=("Segoe UI", 9)).pack(side="right")

    def _panel_label(self, parent, text, col):
        tk.Label(parent, text=text, bg=BG, fg=ACCENT2,
                 font=("Segoe UI", 9, "bold"),
                 anchor="w").grid(row=0, column=col, sticky="ew",
                                  padx=(0 if col else 0, 6 if col == 0 else 0),
                                  pady=(0, 4))

    def _make_editor(self, parent, bg_color, readonly=False):
        frame = tk.Frame(parent, bg=bg_color)
        scroll = tk.Scrollbar(frame, bg=BORDER, troughcolor=BG,
                               activebackground=ACCENT, relief="flat", width=10)
        editor = tk.Text(frame,
                         bg=bg_color, fg=TEXT,
                         insertbackground=ACCENT,
                         selectbackground=ACCENT, selectforeground="#fff",
                         relief="flat", bd=12,
                         font=make_font(11),
                         wrap="none",
                         yscrollcommand=scroll.set,
                         spacing1=2, spacing3=2)
        scroll.config(command=editor.yview)
        scroll.pack(side="right", fill="y")
        editor.pack(side="left", fill="both", expand=True)

        if readonly:
            editor.config(state="disabled", cursor="arrow")

        # pequeno placeholder para o input
        if not readonly:
            placeholder = "Cole aqui suas palavras, uma por linha…\n\nBALÃO\nBISATURI\nCASA\n..."
            editor.insert("1.0", placeholder)
            editor.config(fg=TEXT_DIM)

            def on_focus_in(e):
                if editor.get("1.0", "end-1c") == placeholder:
                    editor.delete("1.0", "end")
                    editor.config(fg=TEXT)

            def on_focus_out(e):
                if not editor.get("1.0", "end-1c").strip():
                    editor.insert("1.0", placeholder)
                    editor.config(fg=TEXT_DIM)

            editor.bind("<FocusIn>",  on_focus_in)
            editor.bind("<FocusOut>", on_focus_out)

        return frame  # retorna o frame wrapper

    # ── Helpers de acesso ao Text ──────────────────────────────────────────
    def _get_input(self) -> str:
        widget = self.input_text.winfo_children()[1]   # Text é o 2º filho
        content = widget.get("1.0", "end-1c")
        # ignora placeholder
        placeholder_start = "Cole aqui suas palavras"
        if content.startswith(placeholder_start):
            return ""
        return content

    def _set_output(self, text: str):
        widget = self.output_text.winfo_children()[1]
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        self._apply_json_highlight(widget)
        widget.config(state="disabled")

    # ── Syntax highlight básico para JSON ──────────────────────────────────
    def _apply_json_highlight(self, widget: tk.Text):
        widget.tag_config("key",    foreground="#7dd3fc")   # azul claro
        widget.tag_config("string", foreground="#86efac")   # verde
        widget.tag_config("punct",  foreground=ACCENT2)     # roxo
        widget.tag_config("num",    foreground="#fdba74")   # laranja

        content = widget.get("1.0", "end")

        def tag_pattern(pattern, tag):
            for m in re.finditer(pattern, content):
                start = f"1.0 + {m.start()} chars"
                end   = f"1.0 + {m.end()} chars"
                widget.tag_add(tag, start, end)

        tag_pattern(r'"[^"]*"\s*:', "key")
        tag_pattern(r':\s*"[^"]*"', "string")
        tag_pattern(r'[\{\}\[\],:]', "punct")
        tag_pattern(r'\b\d+\b', "num")

    # ── Ações ──────────────────────────────────────────────────────────────
    def _import_file(self):
        path = filedialog.askopenfilename(
            title="Selecionar arquivo de palavras",
            filetypes=[("Arquivos de texto", "*.txt"), ("Todos", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                content = f.read()
            widget = self.input_text.winfo_children()[1]
            widget.config(fg=TEXT)
            widget.delete("1.0", "end")
            widget.insert("1.0", content)
            self._update_status(f"✔  Arquivo importado: {path.split('/')[-1]}")
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível ler o arquivo:\n{e}")

    def _convert(self):
        raw = self._get_input()
        if not raw.strip():
            self._update_status("⚠  Nenhuma palavra encontrada.")
            return

        lang = self.lang_var.get().strip() or "pt"
        json_str = words_to_json(raw, lang)
        self._set_output(json_str)

        # estatísticas
        words = [w.strip() for w in raw.splitlines() if w.strip()]
        from collections import defaultdict
        grouped = defaultdict(list)
        for w in words:
            grouped[w[0].upper()].append(w)
        self.stats_var.set(
            f"✔  {len(words)} palavras  ·  {len(grouped)} letras  ·  chave: \"{lang}\""
        )
        self._update_status("Conversão concluída!")

    def _save_json(self):
        content_widget = self.output_text.winfo_children()[1]
        content = content_widget.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showwarning("Aviso", "Nada para salvar. Converta primeiro.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
            title="Salvar JSON"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self._update_status(f"✔  Salvo em: {path.split('/')[-1]}")
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível salvar:\n{e}")

    def _clear_all(self):
        widget_in = self.input_text.winfo_children()[1]
        widget_in.config(fg=TEXT_DIM)
        widget_in.delete("1.0", "end")
        widget_in.insert("1.0", "Cole aqui suas palavras, uma por linha…\n\nBALÃO\nBISATURI\nCASA\n...")

        widget_out = self.output_text.winfo_children()[1]
        widget_out.config(state="normal")
        widget_out.delete("1.0", "end")
        widget_out.config(state="disabled")

        self.stats_var.set("")
        self._update_status("Limpo.")

    def _update_status(self, msg: str):
        self.status_var.set(msg)
        self.after(4000, lambda: self.status_var.set("Pronto."))


if __name__ == "__main__":
    app = App()
    app.mainloop()
