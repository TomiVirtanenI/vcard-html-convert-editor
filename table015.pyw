import re
from sys import path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import tkinter.font as tkfont
import importlib
import pandas as pd
#pd = importlib.import_module("pandas")

import pprint
import ast
import xml.etree.ElementTree as ET
import sys
import html
import unicodedata
import ctypes
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from html.parser import HTMLParser
import os
from pathlib import Path


class _EMLHTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden_depth += 1
        elif tag in ("address", "article", "br", "div", "h1", "h2",
                     "h3", "h4", "li", "p", "section", "tr"):
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.hidden_depth:
            self.hidden_depth -= 1
        elif tag in ("address", "article", "br", "div", "h1", "h2",
                     "h3", "h4", "li", "p", "section", "tr"):
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden_depth:
            self.parts.append(data)

class ODSViewerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ODS Cell Viewer & Editor")
        self.root.geometry("950x550")
        
        self.sheets = {}           # UUSI: Tallentaa kaikki välilehdet {nimi: DataFrame}
        self.current_sheet = None  # UUSI: Aktiivisen välilehden nimi
        self.df = pd.DataFrame()
        self.file_path = None
        self.grid_lines = []
        self.row_height = 26
        self.selected_column = None
        self._eml_orientation_transposed = False
        self._transposed_sheets = set()
        self._eml_bodies_by_record = {}
        self._drop_windows = []
        self._drop_callback = None

        self._setup_styles()
        self._create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.update_idletasks()
        self._enable_file_drop()


    def _setup_styles(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        default_font = ("Segoe UI", 10)
        bold_font = ("Segoe UI", 10, "bold")

        style.configure(".", font=default_font)
        style.configure("TButton", padding=(10, 5))

        style.configure(
            "Treeview",
            rowheight=self.row_height,
            font=default_font,
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#000000",
            bordercolor="#d3d3d3",
            borderwidth=1,
            relief="solid"
        )
        style.layout("Treeview.Item", [
            ("Treeitem.padding", {
                "sticky": "nswe",
                "children": [
                    ("Treeitem.indicator", {"side": "left", "sticky": ""}),
                    ("Treeitem.image", {"side": "left", "sticky": ""}),
                    ("Treeitem.text", {"side": "left", "sticky": ""}),
                ]
            })
        ])
        style.configure(
            "Treeview.Heading",
            font=bold_font,
            padding=(5, 5),
            background="#91b4e3",
            foreground="#000000",
            borderwidth=1,
            relief="solid"
        )
        style.map(
            "Treeview",
            background=[("selected", "#0078d7")],
            foreground=[("selected", "#ffffff")]
        )

    def _on_sheet_changed(self, _event=None):
        new_sheet = self.sheet_var.get()
        if not new_sheet or new_sheet not in self.sheets:
            return
        
        # Tallennetaan nykyisen välilehden muokkaukset muistiin ennen vaihtoa
        if self.current_sheet and self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df
            if self.current_sheet == "EML viestit":
                self._sync_eml_body_registry()

        self.current_sheet = new_sheet
        self.df = self.sheets[new_sheet]
        if new_sheet == "EML viestit":
            self._eml_orientation_transposed = (
                "EML viestit" in getattr(self, "_transposed_sheets", set())
            )
        self.search_var.set("")
        self.populate_tree(self.df)

    def _sync_eml_body_registry(self):
        if getattr(self, "current_sheet", None) != "EML viestit":
            return

        if getattr(self, "_eml_orientation_transposed", False):
            if "Sisältö" not in self.df.index:
                return
            for record_name in self.df.columns:
                if record_name == "EML tietue":
                    continue
                body = str(self.df.at["Sisältö", record_name] or "")
                record_label = str(
                    self.df.at["EML tietue", record_name]
                    if "EML tietue" in self.df.index
                    else record_name
                )
                key = record_label or str(record_name)
                self._eml_bodies_by_record[key] = body
            return

        if "Sisältö" not in self.df.columns:
            return
        for _index, row in self.df.iterrows():
            record_name = str(row.get("EML tietue", "") or "")
            body = str(row.get("Sisältö", "") or "")
            if record_name:
                self._eml_bodies_by_record[record_name] = body

    def _restore_eml_bodies_after_orientation_change(self):
        if getattr(self, "_eml_orientation_transposed", False):
            if "Sisältö" not in self.df.index:
                return
            for record_name in self.df.columns:
                record_label = str(
                    self.df.at["EML tietue", record_name]
                    if "EML tietue" in self.df.index
                    else record_name
                )
                if record_label in self._eml_bodies_by_record:
                    self.df.at["Sisältö", record_name] = (
                        self._eml_bodies_by_record[record_label]
                    )
        else:
            if "Sisältö" not in self.df.columns:
                return
            for index, row in self.df.iterrows():
                record_name = str(row.get("EML tietue", "") or "")
                if record_name in self._eml_bodies_by_record:
                    self.df.at[index, "Sisältö"] = (
                        self._eml_bodies_by_record[record_name]
                    )

        self.sheets["EML viestit"] = self.df

    def toggle_all_table_orientation(self):
        if not getattr(self, "sheets", None):
            messagebox.showinfo(
                "Ei taulukkoa",
                "Avaa tai luo taulukko ensin.",
                parent=self.root,
            )
            return

        if self.current_sheet and self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if self.current_sheet == "EML viestit":
            self._sync_eml_body_registry()

        changed_count = 0
        for sheet_name, sheet_df in list(self.sheets.items()):
            if sheet_df is None or sheet_df.empty:
                continue
            transposed_df = sheet_df.T.copy().astype(object)
            transposed_df.columns = [
                str(column_name)
                for column_name in transposed_df.columns
            ]
            transposed_df.index = [
                str(index_name)
                for index_name in transposed_df.index
            ]
            if sheet_name == "EML viestit":
                eml_record_column = "EML tietue"
                if eml_record_column in transposed_df.index:
                    transposed_df = transposed_df.copy()
            self.sheets[sheet_name] = transposed_df
            changed_count += 1

            if sheet_name in self._transposed_sheets:
                self._transposed_sheets.remove(sheet_name)
            else:
                self._transposed_sheets.add(sheet_name)

        if changed_count:
            self.df = self.sheets.get(self.current_sheet, pd.DataFrame())
            if self.current_sheet == "EML viestit":
                self._eml_orientation_transposed = (
                    "EML viestit" in self._transposed_sheets
                )
                if not self._eml_orientation_transposed:
                    self.df = self.df.reset_index(drop=True)
                self._restore_eml_bodies_after_orientation_change()
            self.selected_column = None
            self.search_var.set("")
            self.populate_tree(self.df)
            if hasattr(self, "status_var"):
                mode = "palautettu" if not self._transposed_sheets else "vaihdettu"
                self.status_var.set(
                    f"Rivit ja sarakkeet {mode} kaikissa taulukoissa "
                    f"({changed_count} taulukkoa)."
                )

    def _prevent_rownum_resize(self, event):
        """Estää rivinumerosarakkeen (#0) reunan raahaamisen."""
        if self.tree.identify_region(event.x, event.y) == "separator":
            if self.tree.identify_column(event.x) == "#0":
                return "break"

    def on_left_click(self, event):
        """Valitsee sarakkeen vasemmalla hiiren painikkeella."""
        region = self.tree.identify_region(event.x, event.y)
        if region not in ("heading", "cell"):
            self._prevent_rownum_resize(event)
            return

        col_id = self.tree.identify_column(event.x)
        if col_id == "#0" or not col_id:
            self.selected_column = None
            self._highlight_selected_column()
            for column_name in self.tree["columns"]:
                self.tree.heading(column_name, text=str(column_name).replace("▶ ", "", 1))
            self._prevent_rownum_resize(event)
            return

        col_idx = int(col_id.replace("#", "")) - 1
        if 0 <= col_idx < len(self.tree["columns"]):
            col_name = str(self.tree["columns"][col_idx])
            self.selected_column = col_name

            # Sarakkeen valinta ei saa olla sekalainen rivivalinnan kanssa.
            for item_id in self.tree.selection():
                self.tree.selection_remove(item_id)

            for column_name in self.tree["columns"]:
                display_text = f"▶ {column_name}" if column_name == col_name else str(column_name)
                self.tree.heading(
                    column_name,
                    text=display_text,
                )

            self._highlight_selected_column()

            self.status_var.set(f"Sarake valittu: {col_name}")

    def _highlight_selected_column(self):
        """Korostaa valitun sisältösarakkeen reunat, ei koko riviä."""
        col_name = getattr(self, "selected_column", None)
        for item_id in self.tree.get_children():
            tags = list(self.tree.item(item_id, "tags"))
            tags = [tag for tag in tags if tag != "selected_column"]
            self.tree.item(item_id, tags=tuple(tags))

        if col_name and col_name not in self.tree["columns"]:
            self.selected_column = None

        self._update_grid_lines()

    def _scroll_selected_column_into_view(self):
        col_name = getattr(self, "selected_column", None)
        columns = list(self.tree["columns"])
        if not col_name or col_name not in columns:
            return

        col_index = columns.index(col_name)
        total_width = sum(self.tree.column(col, "width") for col in columns)
        column_start = sum(
            self.tree.column(col, "width")
            for col in columns[:col_index]
        )
        column_width = self.tree.column(col_name, "width")
        tree_width = self.tree.winfo_width()
        max_scroll_width = max(total_width - tree_width, 1)

        target = column_start - max((tree_width - column_width) * 0.5, 0)
        self.tree.xview_moveto(max(0, min(target / max_scroll_width, 1)))

    def copy_selected_column(self, _event=None):
        """Kopioi valitun sisaltosarakkeen näkyvat arvot."""
        col_name = getattr(self, "selected_column", None)
        if not col_name or col_name not in self.tree["columns"]:
            return

        items = self.tree.selection()
        if not items:
            items = list(self.tree.get_children())

        values = [
            str(self.tree.set(item_id, col_name))
            for item_id in items
        ]
        if values:
            self.root.clipboard_clear()
            self.root.clipboard_append("\n".join(values))
            self.status_var.set(f"Kopioitu {len(values)} arvoa sarakkeesta '{col_name}'.")

    def _get_row_number_width(self):
        """Palauttaa rivinumerosarakkeen leveyden otsakkeen tekstikoon mukaan."""
        style = ttk.Style(self.root)
        font_spec = style.lookup("Treeview.Heading", "font")
        try:
            heading_font = tkfont.Font(font=font_spec) if font_spec else tkfont.nametofont("TkHeadingFont")
        except tk.TclError:
            heading_font = tkfont.Font(family="Segoe UI", size=10, weight="bold")

        padding = 20
        return max(55, heading_font.measure("Rivi") + padding)

    def _fit_column_width(self, col_name, data=None, min_width=80, max_width=None):
        """Laskee sarakkeen leveyden otsikon ja näkyvän sisällön perusteella."""
        font = tkfont.Font(family="Segoe UI", size=10)
        if getattr(self, "current_sheet", None) == "EML viestit":
            min_width = 70
            max_width = 120
        measured_width = font.measure(str(col_name)) + 25

        source = data if data is not None else self.df
        anchor = tk.W
        if col_name in source.columns:
            values = source[col_name].head(100)
            for value in values:
                measured_width = max(measured_width, font.measure(str(value)) + 25)

            non_empty = [value for value in values.tolist() if str(value).strip() not in ("", "nan", "None")]
            if non_empty:
                try:
                    for value in non_empty:
                        float(str(value).replace(",", ".").replace(" ", ""))
                    anchor = tk.E
                except (TypeError, ValueError):
                    unique_texts = {str(value).strip().lower() for value in non_empty}
                    if unique_texts.issubset({"true", "false", "yes", "no", "kylla", "ei", "1", "0"}):
                        anchor = tk.CENTER

        measured_width = max(min_width, measured_width if max_width is None else min(measured_width, max_width))
        self.tree.column(col_name, width=measured_width, minwidth=min_width, anchor=anchor, stretch=False)
        return measured_width

    def fit_all_column_widths(self, data=None):
        """Korjaa kaikkien sarakkeiden leveydet samassa algoritmissa."""
        for col_name in self.tree["columns"]:
            self._fit_column_width(col_name, data=data)

    def _create_widgets(self):
   
        # Asetetaan ikkunalle järkevä minimikoko
        self.root.minsize(850, 500)

        # 1. YLÄRIVI: Tiedostonhallinta (vasen) ja Haku (oikea)
        row1_frame = ttk.Frame(self.root)
        row1_frame.pack(fill=tk.X, padx=12, pady=(12, 6))

        ttk.Button(row1_frame, text="Avaa tiedosto", command=self.open_file).pack(
            side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER
        )
        ttk.Button(
            row1_frame,
            text="Lisää tiedosto",
            command=lambda: self.open_file(append=True)
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(row1_frame, text="Tallenna muutokset", command=self.save_file).pack(
            side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER
        )
        ttk.Button(
            row1_frame,
            text="Vaihda rivit/sarakkeet",
            command=self.toggle_all_table_orientation,
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(row1_frame, text="Poista tuplat", command=self.remove_duplicates).pack(
            side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER
        )
        # Hakukenttä ankkuroituu siististi oikeaan reunaan ja keskelle pystysuunnassa
        search_frame = ttk.Frame(row1_frame)
        search_frame.pack(side=tk.RIGHT, anchor=tk.CENTER)
        
        ttk.Label(search_frame, text="Hae:").pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_data)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=25)
        search_entry.pack(side=tk.LEFT, anchor=tk.CENTER, ipady=2)

        eml_row_frame = ttk.Frame(self.root)
        eml_row_frame.pack(fill=tk.X, padx=12, pady=(0, 6))
        ttk.Label(eml_row_frame, text="EML:").pack(
            side=tk.LEFT, padx=(0, 8), anchor=tk.CENTER
        )
        ttk.Button(
            eml_row_frame,
            text="Avaa EML",
            command=self.open_eml_files
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Avaa kaikki EML",
            command=self.open_all_eml_files
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Lisää EML-tietue",
            command=self.add_eml_record
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Tallenna EML",
            command=self.save_selected_as_eml
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Muokkaa EML body",
            command=self.open_eml_body_editor
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Tallenna kaikki EML",
            command=self.save_all_as_eml
        ).pack(side=tk.LEFT, padx=(0, 15), anchor=tk.CENTER)
        ttk.Button(
            eml_row_frame,
            text="Poista EML-erikoismerkit",
            command=self.clean_eml_table
        ).pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)

        # 2. TOINEN RIVI: Taulukon valinta ja yhdistämisasetukset
        row2_frame = ttk.Frame(self.root)
        row2_frame.pack(fill=tk.X, padx=12, pady=(4, 10))

        ttk.Label(row2_frame, text="Taulukko:").pack(side=tk.LEFT, padx=(0, 6), anchor=tk.CENTER)
        self.sheet_var = tk.StringVar()
        self.sheet_combo = ttk.Combobox(row2_frame, textvariable=self.sheet_var, state="disabled", width=20)
        self.sheet_combo.pack(side=tk.LEFT, padx=(0, 12), anchor=tk.CENTER, ipady=1)
        self.sheet_combo.bind("<<ComboboxSelected>>", self._on_sheet_changed)

        ttk.Separator(row2_frame, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=10, pady=2, anchor=tk.CENTER
        )

        self.has_header_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            row2_frame,
            text="Ensimmäinen rivi on otsikko",
            variable=self.has_header_var,
            command=self._reload_current_file
        ).pack(side=tk.LEFT, anchor=tk.CENTER)

        # 3. TAULUKKONÄKYMÄ JA VIERITYSPALKIT
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        
        self.tree = ttk.Treeview(table_frame, show="tree headings", selectmode="extended")
        self.tree.heading("#0", text="Rivi", anchor=tk.CENTER)
        self.tree.column(
            "#0",
            width=self._get_row_number_width(),
            minwidth=self._get_row_number_width(),
            stretch=False,
            anchor=tk.CENTER,
        )



        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self._on_xscroll)
        self.tree.bind("<Button-1>", self.on_left_click)
        self.tree.bind("<Control-c>", self.copy_selected_column)
        self.tree.configure(
            yscrollcommand=v_scroll.set,
            xscrollcommand=lambda first, last: (h_scroll.set(first, last), self._update_grid_lines())
        )

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Tapahtumakuuntelijat (mukana myös macOS-tuki oikealle klikkaukselle)
        self.tree.bind("<Configure>", lambda _: self._update_grid_lines())
        self.tree.bind("<B1-Motion>", lambda _: self._update_grid_lines())
        self.tree.bind("<ButtonRelease-1>", lambda _: self.root.after(10, self._update_grid_lines))
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-3>", self.on_right_click)
        self.tree.bind("<Button-2>", self.on_right_click)

        # 4. ALAREUNAN TILAPALKKI
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, padx=12, pady=(4, 10))

        ttk.Label(
            status_frame, 
            text="Vinkki: Raahaa tiedosto tähän ikkunaan. Tuplaklikkaa solua muokataksesi.", 
            foreground="#555555",
            font=("Segoe UI", 9)
        ).pack(side=tk.LEFT, anchor=tk.CENTER)

        self.status_var = tk.StringVar(value="")
        ttk.Label(
            status_frame,
            textvariable=self.status_var,
            foreground="#333333",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.RIGHT, anchor=tk.CENTER)

    def _update_row_numbers(self):
        """Päivittää juoksevat rivinumerot säilyttäen sarakkeen kiinteän leveyden."""
        children = self.tree.get_children()

        for idx, row_id in enumerate(children, start=1):
            self.tree.item(row_id, text=str(idx))

        row_number_width = self._get_row_number_width()
        self.tree.column("#0", width=row_number_width, minwidth=row_number_width, stretch=False)
        self.tree.heading("#0", text="Rivi", anchor=tk.CENTER)

    def clear_table(self):
        """Tyhjentää taulukkonäkymän säilyttäen sovelluksen nykyisen tilan."""
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()
        self.tree.heading("#0", text="Rivi", anchor=tk.CENTER)
        self.tree.column(
            "#0",
            width=self._get_row_number_width(),
            minwidth=self._get_row_number_width(),
            stretch=False,
            anchor=tk.CENTER,
        )
        for line in getattr(self, "grid_lines", []):
            line.destroy()
        self.grid_lines.clear()
        self.status_var.set("")

    def _sort_by_column(self, col_name, descending=None):
        """Lajittelee aktiivisen taulukon sarakkeen mukaan ja päivittää näkymän."""
        if col_name not in self.df.columns:
            return

        sort_direction = getattr(self, "_sort_direction", {})
        if descending is None:
            descending = not sort_direction.get(col_name, False)
        sort_direction[col_name] = descending
        self._sort_direction = sort_direction

        try:
            sorted_df = self.df.sort_values(
                by=col_name,
                ascending=not descending,
                kind="stable",
                na_position="last"
            )
        except (TypeError, ValueError):
            sorted_df = self.df.assign(
                _sort_key=self.df[col_name].astype(str).str.lower()
            ).sort_values("_sort_key", ascending=not descending, kind="stable").drop(columns="_sort_key")

        self.df = sorted_df
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df
        self.filter_data()

    def _on_yscroll(self, *args):
        self.tree.yview(*args)
        self._update_grid_lines()

    def _on_xscroll(self, *args):
        self.tree.xview(*args)
        self._update_grid_lines()
    def _reload_current_file(self):
        if self.file_path:
            # Korjattu parametrin nimi: file_path -> path
            self.open_file(path=self.file_path)

    def add_empty_row(self):
        columns = self.tree["columns"]
        if not columns:
            return

        # Lisätään uusi rivi valitun rivin kohdalle; nykyinen rivi siirtyy alaspäin.
        # Jos riviä ei ole valittu, lisätään uusi rivi taulukon loppuun.
        empty_values = ["" for _ in columns]
        new_df_row = pd.DataFrame([empty_values], columns=list(columns))

        selected = self.tree.selection()
        insert_position = len(self.df)

        if selected:
            selected_id = str(selected[0])
            matching_positions = [
                position
                for position, index_value in enumerate(self.df.index)
                if str(index_value) == selected_id
            ]
            if matching_positions:
                insert_position = matching_positions[0]

        self.df = pd.concat(
            [
                self.df.iloc[:insert_position].copy(),
                new_df_row,
                self.df.iloc[insert_position:].copy(),
            ],
            ignore_index=True,
        ).fillna("")

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        # Tyhjennetaan hakuehto, jotta juuri lisatty tyhja rivi naytetaan heti.
        self.search_var.set("")
        self.populate_tree(self.df)

        new_item = str(insert_position)

        # Vieritetään näkymä alas ja valitaan uusi rivi heti muokkausta varten
        self.tree.see(new_item)
        self.tree.selection_set(new_item)
        self._update_grid_lines()

        if hasattr(self, "status_var"):
            self.status_var.set("Uusi tyhjä rivi lisätty; valittu rivi siirtyi alaspäin.")

    def delete_row(self, row_id):
        """Poistaa taulukosta käyttäjän valitseman rivin."""
        matching_indices = [
            index_value
            for index_value in self.df.index
            if str(index_value) == str(row_id)
        ]
        if not matching_indices:
            return

        if not messagebox.askyesno("Vahvista poisto", "Poistetaanko valittu rivi?"):
            return

        self.df = self.df.drop(index=matching_indices[0]).reset_index(drop=True)
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self.filter_data()
        self.status_var.set("Rivi poistettu.")

    def remove_duplicates(self):
        """Poistaa aktiivisesta taulukosta täsmälleen saman sisältöiset rivit."""
        duplicate_count = int(self.df.duplicated().sum())
        if duplicate_count == 0:
            self.status_var.set("Taulukossa ei ole tuplarivejä.")
            return

        if not messagebox.askyesno(
            "Vahvista poisto",
            f"Poistetaanko aktiivisesta taulukosta {duplicate_count} tuplariviä?",
        ):
            return

        self.df = self.df.drop_duplicates(keep="first").reset_index(drop=True)
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self.filter_data()
        self.status_var.set(f"Poistettu {duplicate_count} tuplariviä.")


    def add_empty_column(self, at_column=None):
        # 1. Käytä simpledialog.askstring-funktiota (ei filedialog)
        col_name = simpledialog.askstring(
            "Uusi sarake", "Anna uuden sarakkeen nimi:", parent=self.root
        )
        if not col_name or not col_name.strip():
            return

        col_name = col_name.strip()
        current_cols = list(self.tree["columns"])

        # Estetään duplikaattinimet
        if col_name in current_cols:
            messagebox.showwarning("Huomio", f"Sarake '{col_name}' on jo olemassa.")
            return

        if at_column not in current_cols:
            at_column = self.selected_column if self.selected_column in current_cols else None
        insert_index = current_cols.index(at_column) if at_column else 0

        self.df.insert(insert_index, col_name, "")
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        # 2. Talletetaan nykyisten sarakkeiden asetukset (myös tasaus ja minwidth)
        col_settings = {
            c: {
                "width": self.tree.column(c, "width"),
                "minwidth": self.tree.column(c, "minwidth"),
                "anchor": self.tree.column(c, "anchor"),
                "text": self.tree.heading(c, "text"),
            }
            for c in current_cols
        }

        # Lisää uusi sarake valitun sarakkeen kohdalle; vanha siirtyy oikealle.
        new_cols = current_cols.copy()
        new_cols.insert(insert_index, col_name)
        self.tree["columns"] = new_cols

        # Palautetaan vanhojen sarakkeiden asetukset
        for c in current_cols:
            self.tree.column(
                c,
                width=col_settings[c]["width"],
                minwidth=col_settings[c]["minwidth"],
                anchor=col_settings[c]["anchor"],
            )
            self.tree.heading(
                c,
                text=col_settings[c]["text"],
            )

        # Asetetaan uuden sarakkeen asetukset
        self.tree.heading(
            col_name,
            text=col_name,
        )
        self._fit_column_width(col_name)

        # 4. Päivitetään olemassa olevat rivit suoraan ilman poistamista (säilyttää tagit ja ID:t)
        for item_id in self.tree.get_children(""):
            row_vals = list(self.tree.item(item_id, "values"))
            row_vals.insert(insert_index, "")
            self.tree.item(item_id, values=row_vals)

        # Valitaan lisätty tyhjä sarake ja siirretään näkymä sen kohdalle.
        self.selected_column = col_name
        for column_name in new_cols:
            heading_text = f"▶ {column_name}" if column_name == col_name else str(column_name).replace("▶ ", "", 1)
            self.tree.heading(column_name, text=heading_text)
        self._highlight_selected_column()
        self._scroll_selected_column_into_view()
        if hasattr(self, "_update_grid_lines"):
            self._update_grid_lines()

        if hasattr(self, "status_var"):
            if at_column:
                self.status_var.set(f"Sarake '{col_name}' lisätty sarakkeen '{at_column}' kohdalle.")
            else:
                self.status_var.set(f"Sarake '{col_name}' lisätty taulukon alkuun.")



        
    def _update_grid_lines(self):
        for line in self.grid_lines:
            line.destroy()
        self.grid_lines.clear()

        columns = self.tree["columns"]
        if not columns:
            return

        grid_color = "#d3d3d3"
        tree_width = self.tree.winfo_width()
        tree_height = self.tree.winfo_height()

        # Haetaan ensimmäisen näkyvän rivin sijainti -> tästä saadaan otsikon tarkka alareuna!
        children = self.tree.get_children()
        header_height = self.row_height
        actual_row_height = self.row_height

        for item in children:
            bbox = self.tree.bbox(item)
            if bbox:  # bbox = (x, y, width, height)
                header_height = bbox[1]
                actual_row_height = bbox[3]
                break

        # 1. Pystysuorat ruudukkoviivat; dataruudukko alkaa rivinumeron jälkeen.
        row_number_width = self.tree.column("#0", "width")
        total_width = sum(self.tree.column(col, "width") for col in columns)
        first_frac, _ = self.tree.xview()
        scroll_offset = total_width * first_frac

        current_x = row_number_width - scroll_offset
        if 0 < row_number_width < tree_width:
            separator = tk.Frame(self.tree, bg="#9aa7b5", width=2, height=tree_height - header_height)
            separator.place(x=row_number_width - 1, y=header_height)
            self.grid_lines.append(separator)

        for col in columns:
            col_width = self.tree.column(col, "width")
            current_x += col_width

            if 0 < current_x < tree_width:
                v_line = tk.Frame(self.tree, bg=grid_color, width=1, height=tree_height - header_height)
                v_line.place(x=int(current_x), y=header_height)
                self.grid_lines.append(v_line)

        # 2. Vaakasuorat ruudukkoviivat
        content_left = max(0, row_number_width)
        line_width = min(int(total_width - scroll_offset), tree_width - content_left)
        if line_width > 0:
            current_y = header_height + actual_row_height
            while current_y < tree_height:
                h_line = tk.Frame(self.tree, bg=grid_color, width=line_width, height=1)
                h_line.place(x=content_left, y=current_y)
                self.grid_lines.append(h_line)
                current_y += actual_row_height

        selected_column = getattr(self, "selected_column", None)
        if selected_column in columns:
            selected_index = columns.index(selected_column)
            selected_x = row_number_width - scroll_offset + sum(
                self.tree.column(col, "width") for col in columns[:selected_index]
            )
            selected_width = self.tree.column(selected_column, "width")
            highlight_color = "#2878d0"

            for edge_x in (selected_x, selected_x + selected_width - 2):
                if 0 <= edge_x < tree_width:
                    edge = tk.Frame(
                        self.tree,
                        bg=highlight_color,
                        width=2,
                        height=max(0, tree_height - header_height),
                    )
                    edge.place(x=int(edge_x), y=header_height)
                    self.grid_lines.append(edge)

            visible_left = max(0, int(selected_x))
            visible_right = min(tree_width, int(selected_x + selected_width))
            if visible_right > visible_left:
                top_edge = tk.Frame(
                    self.tree,
                    bg=highlight_color,
                    height=2,
                    width=visible_right - visible_left,
                )
                top_edge.place(x=visible_left, y=max(0, header_height - 2))
                self.grid_lines.append(top_edge)

    
    @staticmethod
    def _clean_eml_text(value, preserve_lines=False):
        text = html.unescape(str(value or ""))
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        cleaned = []
        for character in text:
            category = unicodedata.category(character)
            if character in ("\n", "\t"):
                if preserve_lines or character == "\t":
                    cleaned.append(character)
                continue
            if category.startswith("C"):
                continue
            cleaned.append(character)

        result = "".join(cleaned)
        result = "\n".join(line.rstrip() for line in result.split("\n"))
        if preserve_lines:
            result = re.sub(r"\n{3,}", "\n\n", result).strip()
        else:
            result = re.sub(r"[ \t]{2,}", " ", result)
            result = " ".join(result.split())
        return result

    @staticmethod
    def _safe_eml_filename(value, fallback="eml_viesti"):
        name = unicodedata.normalize("NFKC", str(value or "")).strip()
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
        name = re.sub(r"\s+", " ", name).strip(" .")
        return name or fallback

    @staticmethod
    def _clean_eml_header_name(value):
        name = unicodedata.normalize("NFKC", str(value or "")).strip()
        name = "".join(
            character
            for character in name
            if unicodedata.category(character)[0] != "C"
        )
        name = re.sub(r"[\s:]+", "-", name).strip("- ")
        return name

    @staticmethod
    def _clean_eml_header_value(value):
        text = html.unescape(str(value or "")).replace("\r", " ").replace("\n", " ")
        text = "".join(
            character
            for character in text
            if unicodedata.category(character)[0] != "C"
        )
        return re.sub(r"\s+", " ", text).strip()

    def clean_eml_table(self):
        if getattr(self, "current_sheet", None) != "EML viestit":
            messagebox.showinfo(
                "Valitse EML-taulukko",
                "Avaa EML-tiedostoja ja valitse EML viestit -välilehti.",
                parent=self.root,
            )
            return

        cleaned_df = self.df.copy()
        if "Sisältö" in cleaned_df.index:
            cleaned_df.index = [
                self._clean_eml_text(index_name)
                for index_name in cleaned_df.index
            ]
            cleaned_df.columns = [
                self._clean_eml_text(column_name)
                for column_name in cleaned_df.columns
            ]
            for field_name in cleaned_df.index:
                preserve_lines = field_name == "Sisältö"
                cleaned_df.loc[field_name] = cleaned_df.loc[field_name].apply(
                    lambda value: self._clean_eml_text(
                        value,
                        preserve_lines=preserve_lines,
                    )
                )
        else:
            cleaned_df.columns = [
                self._clean_eml_text(column_name)
                for column_name in cleaned_df.columns
            ]
            for column_name in cleaned_df.columns:
                preserve_lines = column_name == "Sisältö"
                cleaned_df[column_name] = cleaned_df[column_name].apply(
                    lambda value: self._clean_eml_text(
                        value,
                        preserve_lines=preserve_lines,
                    )
                )

        self.df = cleaned_df.astype(object).fillna("")
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df
        self.search_var.set("")
        self.populate_tree(self.df)
        if hasattr(self, "status_var"):
            self.status_var.set("Erikoismerkit poistettu EML-taulukon arvoista.")

    def open_eml_files(self):
        paths = filedialog.askopenfilenames(
            title="Avaa EML-sähköpostiviestit",
            filetypes=[
                ("EML-sähköpostiviestit", "*.eml"),
                ("Kaikki tiedostot", "*.*"),
            ],
        )
        if paths:
            self._eml_orientation_transposed = False
            self.open_file(list(paths), append=False)

    def _enable_file_drop(self):
        if os.name != "nt":
            return

        from ctypes import wintypes

        subclass_proc_type = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t,
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
            ctypes.c_size_t,
            ctypes.c_size_t,
        )

        self._set_window_subclass = ctypes.windll.comctl32.SetWindowSubclass
        self._set_window_subclass.argtypes = [
            wintypes.HWND,
            subclass_proc_type,
            ctypes.c_size_t,
            ctypes.c_size_t,
        ]
        self._set_window_subclass.restype = wintypes.BOOL

        self._remove_window_subclass = ctypes.windll.comctl32.RemoveWindowSubclass
        self._remove_window_subclass.argtypes = [
            wintypes.HWND,
            subclass_proc_type,
            ctypes.c_size_t,
        ]
        self._remove_window_subclass.restype = wintypes.BOOL

        self._def_subclass_proc = ctypes.windll.comctl32.DefSubclassProc
        self._def_subclass_proc.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        self._def_subclass_proc.restype = ctypes.c_ssize_t

        self._drag_accept_files = ctypes.windll.shell32.DragAcceptFiles
        self._drag_accept_files.argtypes = [wintypes.HWND, wintypes.BOOL]
        self._drag_accept_files.restype = None

        self._drag_query_file = ctypes.windll.shell32.DragQueryFileW
        self._drag_query_file.argtypes = [
            wintypes.HANDLE,
            wintypes.UINT,
            wintypes.LPWSTR,
            wintypes.UINT,
        ]
        self._drag_query_file.restype = wintypes.UINT

        self._drag_finish = ctypes.windll.shell32.DragFinish
        self._drag_finish.argtypes = [wintypes.HANDLE]
        self._drag_finish.restype = None

        subclass_id = id(self)

        def window_proc(hwnd, message, wparam, lparam, _subclass_id, _ref_data):
            if message == 0x0233:  # WM_DROPFILES
                error = None
                try:
                    paths = self._paths_from_drop(wparam)
                    self.root.after_idle(self._process_dropped_files, paths)
                except Exception as exception:
                    error = exception
                finally:
                    try:
                        self._drag_finish(wparam)
                    except Exception as exception:
                        if error is None:
                            error = exception
                if error is not None:
                    try:
                        self.root.after_idle(self._show_drop_error, error)
                    except tk.TclError:
                        pass
                return 0
            return self._def_subclass_proc(hwnd, message, wparam, lparam)

        self._drop_callback = subclass_proc_type(window_proc)
        try:
            for widget in self._all_widgets(self.root):
                hwnd = widget.winfo_id()
                if hwnd in self._drop_windows:
                    continue
                if not self._set_window_subclass(
                    hwnd,
                    self._drop_callback,
                    subclass_id,
                    0,
                ):
                    raise ctypes.WinError()
                self._drop_windows.append(hwnd)
                self._drag_accept_files(hwnd, True)
        except OSError as error:
            self._disable_file_drop()
            messagebox.showerror(
                "Tiedostojen raahaus ei ole käytettävissä",
                str(error),
                parent=self.root,
            )

    @staticmethod
    def _all_widgets(widget):
        yield widget
        for child in widget.winfo_children():
            yield from ODSViewerApp._all_widgets(child)

    def _paths_from_drop(self, drop_handle):
        count = self._drag_query_file(drop_handle, 0xFFFFFFFF, None, 0)
        paths = []
        for index in range(count):
            length = self._drag_query_file(drop_handle, index, None, 0)
            buffer = ctypes.create_unicode_buffer(length + 1)
            self._drag_query_file(drop_handle, index, buffer, length + 1)
            paths.append(buffer.value)
        return paths

    def _open_dropped_files(self, paths):
        paths = [str(path) for path in paths if Path(path).is_file()]
        if not paths:
            return

        supported_suffixes = {
            ".ods", ".xlsx", ".xml", ".json", ".txt", ".csv",
            ".py", ".vcf", ".ba2", ".eml"
        }
        unsupported_paths = [
            path for path in paths
            if Path(path).suffix.casefold() not in supported_suffixes
        ]
        if unsupported_paths:
            names = ", ".join(Path(path).name for path in unsupported_paths)
            messagebox.showwarning(
                "Ei tuettu tiedosto",
                f"Nämä tiedostot ohitettiin:\n{names}",
                parent=self.root,
            )
            paths = [
                path for path in paths
                if Path(path).suffix.casefold() in supported_suffixes
            ]
        if not paths:
            return

        eml_paths = [
            path
            for path in paths
            if Path(path).suffix.casefold() == ".eml"
        ]
        other_paths = [
            path
            for path in paths
            if Path(path).suffix.casefold() != ".eml"
        ]

        if eml_paths:
            append_eml = (
                getattr(self, "current_sheet", None) == "EML viestit"
                and bool(getattr(self, "df", None) is not None and not self.df.empty)
            )
            if not append_eml:
                self._eml_orientation_transposed = False
            self.open_file(eml_paths, append=append_eml)

        for path in other_paths:
            self.open_file(path, append=True)

        if hasattr(self, "status_var"):
            self.status_var.set(f"Raahattu {len(paths)} tiedostoa.")

    def _process_dropped_files(self, paths):
        try:
            self._open_dropped_files(paths)
        except Exception as error:
            self._show_drop_error(error)

    def _show_drop_error(self, error):
        messagebox.showerror(
            "Raahatun tiedoston avaaminen epäonnistui",
            str(error),
            parent=self.root,
        )

    def _disable_file_drop(self):
        if not hasattr(self, "_remove_window_subclass"):
            return
        for hwnd in self._drop_windows:
            if hasattr(self, "_drag_accept_files"):
                self._drag_accept_files(hwnd, False)
            self._remove_window_subclass(
                hwnd,
                self._drop_callback,
                id(self),
            )
        self._drop_windows.clear()

    def _close(self):
        self._disable_file_drop()
        self.root.destroy()

    def open_all_eml_files(self):
        folder = filedialog.askdirectory(
            title="Valitse kansio, josta kaikki EML-tiedostot avataan",
            mustexist=True,
        )
        if not folder:
            return

        paths = sorted(
            str(path)
            for path in Path(folder).rglob("*")
            if path.is_file() and path.suffix.casefold() == ".eml"
        )
        if not paths:
            messagebox.showinfo(
                "Ei EML-tiedostoja",
                f"Kansiosta eikä sen alikansioista ei löytynyt .eml-tiedostoja:\n{folder}",
                parent=self.root,
            )
            return

        self._eml_orientation_transposed = False
        self.open_file(paths, append=False)

    def _eml_part_text(self, part):
        payload = part.get_payload(decode=True)
        if payload is None:
            content = part.get_content()
            return content if isinstance(content, str) else ""

        charset = part.get_content_charset() or "utf-8"
        try:
            return payload.decode(charset, errors="replace")
        except LookupError:
            return payload.decode("utf-8", errors="replace")

    def _eml_body_text(self, message):
        plain_parts = []
        html_parts = []
        for part in message.walk():
            if part.is_multipart():
                continue
            if part.get_content_disposition() == "attachment" or part.get_filename():
                continue
            content_type = part.get_content_type()
            if content_type == "text/plain":
                plain_parts.append(self._eml_part_text(part))
            elif content_type == "text/html":
                html_parts.append(self._eml_part_text(part))

        if plain_parts:
            return "\n\n".join(text for text in plain_parts if text.strip())
        if html_parts:
            extractor = _EMLHTMLTextExtractor()
            extractor.feed("\n".join(html_parts))
            return "".join(extractor.parts).strip()
        return ""

    def _open_eml_sheets(self, paths):
        records = []
        header_names = []
        header_columns = {}
        errors = []
        seen_paths = set()
        for eml_path in paths:
            normalized_path = os.path.normcase(os.path.abspath(str(eml_path)))
            if normalized_path in seen_paths:
                continue
            seen_paths.add(normalized_path)

            try:
                with open(eml_path, "rb") as eml_file:
                    message = BytesParser(policy=policy.default).parse(eml_file)

                attachment_names = [
                    self._clean_eml_text(part.get_filename() or "")
                    for part in message.walk()
                    if part.get_filename()
                ]
                record = {
                    "Tiedosto": self._clean_eml_text(str(eml_path)),
                    "Sisältö": self._clean_eml_text(
                        self._eml_body_text(message),
                        preserve_lines=True,
                    ),
                    "Liitteet": "; ".join(attachment_names),
                }
                for header_name, header_value in message.items():
                    column_name = self._clean_eml_text(str(header_name))
                    normalized_name = column_name.casefold()
                    if normalized_name not in header_columns:
                        header_columns[normalized_name] = column_name
                        header_names.append(column_name)

                    canonical_column = header_columns[normalized_name]
                    value = self._clean_eml_text(str(header_value))
                    if canonical_column in record:
                        existing_value = str(record[canonical_column])
                        if value and value not in existing_value.split("; "):
                            record[canonical_column] = (
                                f"{existing_value}; {value}"
                                if existing_value
                                else value
                            )
                    else:
                        record[canonical_column] = value
                records.append(record)
            except Exception as error:
                errors.append(f"{eml_path}: {error}")

        if not records:
            raise ValueError("EML-tiedostoista ei voitu lukea viestejä.\n" + "\n".join(errors))
        if errors:
            messagebox.showwarning(
                "Jotkin EML-tiedostot eivät auenneet",
                "\n".join(errors),
                parent=self.root,
            )

        field_names = ["EML tietue", "Tiedosto", "Sisältö", "Liitteet"] + header_names
        records_for_df = []
        used_names = set()
        for record_number, record in enumerate(records, start=1):
            source_path = record.get("Tiedosto", "")
            source_name = Path(source_path).stem if source_path else f"EML_{record_number}"
            base_name = f"{record_number:02d} - {source_name}"
            record_name = base_name
            duplicate_number = 2
            while record_name in used_names:
                record_name = f"{base_name} ({duplicate_number})"
                duplicate_number += 1
            used_names.add(record_name)
            record_row = {"EML tietue": record_name}
            record_row.update(record)
            records_for_df.append(record_row)

        df = pd.DataFrame(records_for_df, columns=field_names).fillna("")
        df = df.astype(object)
        self._eml_bodies_by_record = {
            str(record_row["EML tietue"]): str(record_row.get("Sisältö", "") or "")
            for record_row in records_for_df
        }
        return {"EML viestit": df}

    @staticmethod
    def _replace_eml_body(message, text):
        if not message.is_multipart():
            message.set_content(
                "".join(
                    character
                    for character in str(text or "")
                    if unicodedata.category(character)[0] != "C"
                    or character in "\r\n\t"
                ).replace("\r\n", "\n").replace("\r", "\n")
            )
            return

        body_parts = []

        def find_body_parts(parent):
            payload = parent.get_payload()
            if not isinstance(payload, list):
                return
            for part in list(payload):
                if part.is_multipart():
                    find_body_parts(part)
                elif (
                    part.get_content_disposition() != "attachment"
                    and not part.get_filename()
                    and part.get_content_type() in ("text/plain", "text/html")
                ):
                    body_parts.append((parent, part))

        find_body_parts(message)
        if not body_parts:
            new_part = EmailMessage(policy=policy.default)
            new_part.set_content(text)
            message.get_payload().insert(0, new_part)
            return

        first_parent, first_part = body_parts[0]
        cleaned_body = "".join(
            character
            for character in str(text or "")
            if unicodedata.category(character)[0] != "C"
            or character in "\r\n\t"
        ).replace("\r\n", "\n").replace("\r", "\n")
        first_part.set_content(cleaned_body)
        for parent, part in body_parts[1:]:
            parent.get_payload().remove(part)

    def _row_to_eml_message(self, row):
        source_path = str(row.get("Tiedosto", "") or "")
        message = None
        if source_path and os.path.isfile(source_path):
            try:
                with open(source_path, "rb") as eml_file:
                    message = BytesParser(policy=policy.default).parse(eml_file)
            except (OSError, ValueError):
                message = None

        if message is None:
            message = EmailMessage(policy=policy.default)

        core_columns = {"Tiedosto", "Sisältö", "Liitteet"}
        if isinstance(row, pd.Series):
            row_headers = list(row.index)
        else:
            row_headers = list(row.keys())

        for eml_name in row_headers:
            if eml_name in core_columns or str(eml_name) == "EML tietue":
                continue
            header_name = self._clean_eml_header_name(eml_name)
            if not header_name:
                continue
            value = self._clean_eml_header_value(row.get(eml_name, "") or "")
            if eml_name in message:
                if value:
                    message.replace_header(str(eml_name), value)
                else:
                    del message[str(eml_name)]
            elif value:
                message[header_name] = value

        self._replace_eml_body(message, str(row.get("Sisältö", "") or ""))
        return message

    def _get_selected_eml_row(self):
        if self.current_sheet != "EML viestit":
            messagebox.showinfo(
                "Valitse EML-taulukko",
                "Avaa EML-viestit ensin ja valitse sitten yksi rivi.",
                parent=self.root,
            )
            return None

        if "Sisältö" in self.df.index:
            record_name = getattr(self, "selected_column", None)
            if record_name not in self.df.columns:
                messagebox.showinfo(
                    "Ei valittua EML-tietuetta",
                    "Valitse EML-tiedoston sarake taulukosta.",
                    parent=self.root,
                )
                return None
            return self.df[record_name]

        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo(
                "Ei valittua EML-tietuetta",
                "Valitse EML-tietueen rivi taulukosta.",
                parent=self.root,
            )
            return None
        row_id = str(selection[0])
        matching_indices = [
            index
            for index in self.df.index
            if str(index) == row_id
        ]
        if not matching_indices:
            return None
        return self.df.loc[matching_indices[0]]

    def save_selected_as_eml(self):
        row = self._get_selected_eml_row()
        if row is None:
            return

        source_path = str(row.get("Tiedosto", "") or "")
        if source_path:
            stem = self._safe_eml_filename(Path(source_path).stem)
            initial_dir = str(Path(source_path).parent)
        else:
            stem = "eml_viesti"
            initial_dir = None

        save_path = filedialog.asksaveasfilename(
            title="Tallenna muokattu EML-tiedosto",
            initialdir=initial_dir,
            initialfile=f"{stem}_edited.eml",
            defaultextension=".eml",
            filetypes=[
                ("EML-sähköpostiviesti", "*.eml"),
                ("Kaikki tiedostot", "*.*"),
            ],
        )
        if not save_path:
            return

        try:
            message = self._row_to_eml_message(row)
            with open(save_path, "xb") as eml_file:
                eml_file.write(message.as_bytes(policy=policy.default))
        except FileExistsError:
            messagebox.showerror(
                "Tiedosto on jo olemassa",
                "Valitse uusi tiedostonimi. Alkuperäistä tiedostoa ei ylikirjoitettu.",
                parent=self.root,
            )
        except (OSError, ValueError, TypeError, UnicodeError) as error:
            messagebox.showerror("EML-tiedoston tallennus epäonnistui", str(error), parent=self.root)

    def open_eml_body_editor(self):
        if self.current_sheet != "EML viestit":
            messagebox.showinfo(
                "Valitse EML-taulukko",
                "Avaa EML-tiedostoja ja valitse EML viestit -välilehti.",
                parent=self.root,
            )
            return

        transposed_layout = getattr(
            self,
            "_eml_orientation_transposed",
            "Sisältö" in self.df.index,
        )
        record_name = None
        target_idx = None

        if transposed_layout:
            record_name = getattr(self, "selected_column", None)
            if record_name not in self.df.columns:
                messagebox.showinfo(
                    "Ei valittua EML-tietuetta",
                    "Valitse EML-tiedoston sarake taulukosta.",
                    parent=self.root,
                )
                return
            current_body = str(self.df.at["Sisältö", record_name] or "")
        else:
            row = self._get_selected_eml_row()
            if row is None:
                messagebox.showinfo(
                    "Ei valittua EML-tietuetta",
                    "Valitse EML-tietueen rivi taulukosta.",
                    parent=self.root,
                )
                return
            record_name = str(row.get("EML tietue", "") or "")
            target_idx = row.name
            if "Sisältö" not in self.df.columns:
                messagebox.showwarning(
                    "EML-runoa ei löytynyt",
                    "Valitussa EML-taulukossa ei ole Sisältö-saraketta.",
                    parent=self.root,
                )
                return
            current_body = str(self.df.at[target_idx, "Sisältö"] or "")

        if not transposed_layout and "Sisältö" not in self.df.columns:
            messagebox.showwarning(
                "EML-runoa ei löytynyt",
                "Valitussa EML-taulukossa ei ole Sisältö-saraketta.",
                parent=self.root,
            )
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Muokkaa EML body: {record_name}")
        dialog.geometry("800x600")
        dialog.minsize(500, 350)
        dialog.transient(self.root)

        text_frame = ttk.Frame(dialog, padding=10)
        text_frame.pack(fill=tk.BOTH, expand=True)
        editor = tk.Text(text_frame, wrap=tk.WORD, undo=True)
        scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=editor.yview)
        editor.configure(yscrollcommand=scroll.set)
        editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        editor.insert("1.0", current_body)
        editor.mark_set(tk.INSERT, "1.0")
        editor.see(tk.INSERT)
        editor.focus()

        def save_body(_event=None):
            updated_body = editor.get("1.0", "end-1c")
            if transposed_layout:
                self.df.at["Sisältö", record_name] = updated_body
                record_label = str(
                    self.df.at["EML tietue", record_name]
                    if "EML tietue" in self.df.index
                    else record_name
                )
                self._eml_bodies_by_record[record_label] = updated_body
                if str(record_name) in self.tree["columns"]:
                    self.tree.set("Sisältö", record_name, updated_body)
                self._fit_column_width(record_name)
            else:
                self.df.at[target_idx, "Sisältö"] = updated_body
                self._eml_bodies_by_record[record_name] = updated_body
                if str(target_idx) in self.tree.get_children():
                    self.tree.set(str(target_idx), "Sisältö", updated_body)
                self._fit_column_width("Sisältö")

            if self.current_sheet in self.sheets:
                self.sheets[self.current_sheet] = self.df

            self._update_grid_lines()
            if hasattr(self, "status_var"):
                self.status_var.set("EML body tallennettu valitun tietueen sarakkeeseen.")
            dialog.destroy()

        button_frame = ttk.Frame(dialog, padding=(10, 0, 10, 10))
        button_frame.pack(fill=tk.X)
        ttk.Button(button_frame, text="Tallenna", command=save_body).pack(
            side=tk.RIGHT, padx=(5, 0)
        )
        ttk.Button(button_frame, text="Peruuta", command=dialog.destroy).pack(
            side=tk.RIGHT
        )
        editor.bind("<Control-Return>", save_body)
        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def add_eml_record(self):
        if self.current_sheet != "EML viestit":
            messagebox.showinfo(
                "Valitse EML-taulukko",
                "Avaa EML-tiedostoja ja valitse EML viestit -välilehti.",
                parent=self.root,
            )
            return

        if "Sisältö" in self.df.index:
            record_number = len(self.df.columns) + 1
            base_name = f"{record_number:02d} - Uusi EML"
            record_name = base_name
            duplicate_number = 2
            while record_name in self.df.columns:
                record_name = f"{base_name} ({duplicate_number})"
                duplicate_number += 1

            self.df[record_name] = ""
            self.df[record_name] = self.df[record_name].astype(object)
            if "EML tietue" in self.df.index:
                self.df.at["EML tietue", record_name] = record_name

            if self.current_sheet in self.sheets:
                self.sheets[self.current_sheet] = self.df

            self.search_var.set("")
            self.populate_tree(self.df)
            self.selected_column = record_name
            self._highlight_selected_column()
            self._scroll_selected_column_into_view()
            self._update_grid_lines()
            if hasattr(self, "status_var"):
                self.status_var.set("Uusi tyhjä EML-tietuesarake lisätty ja valittu.")
            return

        record_number = len(self.df) + 1
        base_name = f"{record_number:02d} - Uusi EML"
        record_name = base_name
        duplicate_number = 2
        existing_names = set(self.df["EML tietue"].astype(str)) if "EML tietue" in self.df.columns else set()
        while record_name in existing_names:
            record_name = f"{base_name} ({duplicate_number})"
            duplicate_number += 1

        new_row = {column_name: "" for column_name in self.df.columns}
        if "EML tietue" in new_row:
            new_row["EML tietue"] = record_name
        self.df = pd.concat(
            [self.df, pd.DataFrame([new_row], columns=self.df.columns)],
            ignore_index=True,
        ).fillna("").astype(object)

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self.search_var.set("")
        self.populate_tree(self.df)
        new_item = str(len(self.df) - 1)
        self.tree.see(new_item)
        self.tree.selection_set(new_item)
        self._update_grid_lines()

        if hasattr(self, "status_var"):
            self.status_var.set("Uusi tyhjä EML-tietuesarake lisätty ja valittu.")

    def save_all_as_eml(self):
        if self.current_sheet != "EML viestit" or self.df is None or self.df.empty:
            messagebox.showinfo(
                "Ei EML-rivejä",
                "Avaa ensin EML-tiedostoja EML-taulukkoon.",
                parent=self.root,
            )
            return

        output_dir = filedialog.askdirectory(
            title="Valitse kansio EML-tiedostojen tallennukseen",
            mustexist=True,
        )
        if not output_dir:
            return

        record_names = list(self.df["EML tietue"].astype(str)) if "EML tietue" in self.df.columns else [
            f"{index + 1:02d}" for index in range(len(self.df))
        ]
        if "Sisältö" in self.df.index:
            record_names = list(self.df.columns)

        digits = max(2, len(str(len(record_names))))
        destinations = []
        for index, record_name in enumerate(record_names, start=1):
            if "Sisältö" in self.df.index:
                row = self.df[record_name]
            else:
                row = self.df.iloc[index - 1]
            source_path = str(row.get("Tiedosto", "") or "")
            source_name = (
                self._safe_eml_filename(Path(source_path).stem)
                if source_path
                else f"eml_viesti_{index}"
            )
            destinations.append(
                Path(output_dir) / f"{index:0{digits}d}_{source_name}_edited.eml"
            )

        existing_files = [str(path) for path in destinations if path.exists()]
        if existing_files:
            messagebox.showerror(
                "Tiedostot ovat jo olemassa",
                "Tallennus keskeytetään. Valitse toinen kansio tai poista nämä tiedostot:\n"
                + "\n".join(existing_files),
                parent=self.root,
            )
            return

        saved_count = 0
        try:
            for record_name, destination in zip(record_names, destinations):
                if "Sisältö" in self.df.index:
                    row = self.df[record_name]
                else:
                    record_index = record_names.index(record_name)
                    row = self.df.iloc[record_index]
                message = self._row_to_eml_message(row)
                with open(destination, "xb") as eml_file:
                    eml_file.write(message.as_bytes(policy=policy.default))
                saved_count += 1
        except (OSError, ValueError, TypeError, UnicodeError) as error:
            messagebox.showerror(
                "Sarjatallennus keskeytyi",
                f"Tallennettu {saved_count} / {len(destinations)} tiedostoa.\n\n{error}",
                parent=self.root,
            )
            return

        messagebox.showinfo(
            "Tallennus valmis",
            f"Tallennettiin {saved_count} EML-tiedostoa kansioon:\n{output_dir}",
            parent=self.root,
        )

    def _apply_opened_sheets(self, new_sheets, append, file_path):
        if not append or not getattr(self, "sheets", None):
            if hasattr(self, "clear_table"):
                self.clear_table()
            self.sheets = new_sheets
        else:
            first_new_df = list(new_sheets.values())[0]
            existing_df = self.sheets[self.current_sheet]
            if self.current_sheet == "EML viestit":
                if getattr(self, "_eml_orientation_transposed", False):
                    transposed_new_df = first_new_df.T.copy().astype(object)
                    transposed_new_df.columns = [
                        str(column_name)
                        for column_name in transposed_new_df.columns
                    ]
                    transposed_new_df.index = [
                        str(index_name)
                        for index_name in transposed_new_df.index
                    ]
                    combined_df = pd.concat(
                        [existing_df, transposed_new_df],
                        axis=1,
                    ).fillna("")
                    used_columns = set()
                    unique_columns = []
                    for column_name in combined_df.columns:
                        unique_name = str(column_name)
                        duplicate_number = 2
                        while unique_name in used_columns:
                            unique_name = f"{column_name} ({duplicate_number})"
                            duplicate_number += 1
                        used_columns.add(unique_name)
                        unique_columns.append(unique_name)
                    combined_df.columns = unique_columns
                else:
                    combined_df = pd.concat(
                        [existing_df, first_new_df],
                        ignore_index=True,
                    ).fillna("")
                combined_df = combined_df.loc[
                    :, ~combined_df.columns.duplicated()
                ].astype(object)
            else:
                combined_df = pd.concat(
                    [existing_df, first_new_df],
                    ignore_index=True,
                ).fillna("")
            self.sheets[self.current_sheet] = combined_df

            for name, df in list(new_sheets.items())[1:]:
                unique_name = name if name not in self.sheets else f"{name}_uusi"
                self.sheets[unique_name] = df

        sheet_names = list(self.sheets.keys())
        self.sheet_combo["values"] = sheet_names
        if len(sheet_names) > 1:
            self.sheet_combo.configure(state="readonly")
        else:
            self.sheet_combo.configure(state="disabled")

        if not append:
            self.current_sheet = sheet_names[0]
            self.sheet_var.set(self.current_sheet)
            self.file_path = file_path
            self.root.title(f"Spreadsheet Viewer & Editor - {file_path}")

        self.df = self.sheets[self.current_sheet]
        self.search_var.set("")
        self.populate_tree(self.df)

    def open_file(self, path=None, append=False):
        if isinstance(path, (list, tuple)):
            eml_paths = list(path)
            if eml_paths:
                try:
                    new_sheets = self._open_eml_sheets(eml_paths)
                    self._apply_opened_sheets(new_sheets, append, eml_paths[0])
                except Exception as e:
                    messagebox.showerror("Virhe", f"EML-tiedostojen avaaminen epäonnistui:\n{e}")
            return

        if not path:
            path = filedialog.askopenfilename(
                title="Valitse taulukkolaskentatiedosto",
                filetypes=[
                    ("Kaikki tuetut", "*.ods *.xlsx *.xml *.json *.txt *.csv *.py *.vcf *.ba2 *.eml"),
                    ("Puhelimen varmuuskopio", "*.ba2"),
                    ("OpenDocument Spreadsheet", "*.ods"),
                    ("Excel-työkirja", "*.xlsx"),
                    ("XML-tiedosto", "*.xml"),
                    ("JSON-tiedosto", "*.json"),
                    ("EML-sähköpostiviestit", "*.eml"),
                    ("vCard-yhteystiedot", "*.vcf"),
                    ("Python-lista", "*.py"),
                    ("Tekstitietokanta (|-erotin)", "*.txt"),
                    ("CSV-tiedosto", "*.csv"),
                    ("Kaikki tiedostot", "*.*")
                ]
            )
        if not path:
            return

        try:
            ext = path.lower()
            has_header = self.has_header_var.get()
            header_arg = 0 if has_header else None
            
            new_sheets = {}

            if ext.endswith(".eml"):
                new_sheets = self._open_eml_sheets([path])

            elif ext.endswith((".vcf", ".ba2")):
                new_sheets = self._open_vcard_sheets(path)

            elif ext.endswith(".json"):
                orient_mode = "records" if has_header else "values"
                df = pd.read_json(path, orient=orient_mode).fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".py"):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                start_idx = content.find("[")
                if start_idx == -1:
                    raise ValueError("Tiedostosta ei löytynyt Python-listaa.")
                raw_list = ast.literal_eval(content[start_idx:])

                if not isinstance(raw_list, list) or len(raw_list) == 0:
                    df = pd.DataFrame()
                elif has_header:
                    df = pd.DataFrame(raw_list[1:], columns=raw_list[0]).fillna("")
                else:
                    df = pd.DataFrame(raw_list).fillna("")
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]

                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".txt"):
                df = pd.read_csv(path, sep="|", header=header_arg, encoding="utf-8").fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".csv"):
                df = pd.read_csv(path, sep=";", header=header_arg, encoding="utf-8-sig").fillna("")
                if not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]
                new_sheets["Taulukko 1"] = df

            elif ext.endswith(".xml"):
                try:
                    # 1. Kokeillaan ensin SMS-varmuuskopion <sms>-tägejä
                    df = pd.read_xml(path, xpath=".//sms", encoding="utf-8", parser="etree")
                except ValueError:
                    try:
                        # 2. Jos <sms>-tägejä ei ole, luetaan tavallisena XML-tiedostona
                        df = pd.read_xml(path, encoding="utf-8", parser="etree")
                    except ValueError:
                        # Jos XML on täysin tyhjä eikä rivejä löydy
                        df = pd.DataFrame()
                except ET.ParseError as e:
                    # Jos XML-tiedosto on korruptoitunut (esim. rikkinäiset erikoismerkit)
                    raise ValueError(f"XML-tiedosto on viallinen tai väärässä muodossa: {e}")

                df = df.fillna("")

                # Valitaan pelkkä 'body'-sarake, jos se löytyy
                #if "body" in df.columns:
                #    df = df[["body"]]
                if not df.empty and not has_header:
                    df.columns = [f"Sarake {i + 1}" for i in range(len(df.columns))]

                new_sheets["Taulukko 1"] = df
            elif ext.endswith(".ods"):
                # Luetaan kaikki LibreOffice Calc -välilehdet.
                raw_sheets = pd.read_excel(
                    path,
                    engine="odf",
                    sheet_name=None,
                    header=header_arg
                )
                for sheet_name, sheet_df in raw_sheets.items():
                    sheet_df = sheet_df.fillna("")
                    if not has_header:
                        sheet_df.columns = [
                            f"Sarake {i + 1}" for i in range(len(sheet_df.columns))
                        ]
                    new_sheets[str(sheet_name)] = sheet_df
            elif ext.endswith(".xlsx"):
                # Luetaan kaikki Excel-välilehdet.
                raw_sheets = pd.read_excel(
                    path,
                    engine="openpyxl",
                    sheet_name=None,
                    header=header_arg
                )
                for sheet_name, sheet_df in raw_sheets.items():
                    sheet_df = sheet_df.fillna("")
                    if not has_header:
                        sheet_df.columns = [
                            f"Sarake {i + 1}" for i in range(len(sheet_df.columns))
                        ]
                    new_sheets[str(sheet_name)] = sheet_df
            else:
                raise ValueError("Tiedostomuotoa ei tueta.")

            # Käsitellään vanhat tiedot sen mukaan, lisätäänkö perään (append) vai korvataanko
            if not append or not getattr(self, "sheets", None):
                if hasattr(self, "clear_table"):
                    self.clear_table()
                self.sheets = new_sheets
            
            
            else:
                first_new_df = list(new_sheets.values())[0]
                if self.current_sheet == "EML viestit" and ext.endswith(".eml"):
                    existing_df = self.sheets[self.current_sheet]
                    if getattr(self, "_eml_orientation_transposed", False):
                        transposed_new_df = first_new_df.T.copy().astype(object)
                        transposed_new_df.columns = [
                            str(column_name)
                            for column_name in transposed_new_df.columns
                        ]
                        transposed_new_df.index = [
                            str(index_name)
                            for index_name in transposed_new_df.index
                        ]
                        combined_df = pd.concat(
                            [existing_df, transposed_new_df],
                            axis=1,
                        ).fillna("")
                        used_columns = set()
                        unique_columns = []
                        for column_name in combined_df.columns:
                            unique_name = str(column_name)
                            duplicate_number = 2
                            while unique_name in used_columns:
                                unique_name = f"{column_name} ({duplicate_number})"
                                duplicate_number += 1
                            used_columns.add(unique_name)
                            unique_columns.append(unique_name)
                        combined_df.columns = unique_columns
                    else:
                        combined_df = pd.concat(
                            [existing_df, first_new_df],
                            ignore_index=True,
                        ).fillna("")
                else:
                    combined_df = pd.concat(
                        [self.sheets[self.current_sheet], first_new_df],
                        ignore_index=True,
                    ).fillna("")
                
                self.sheets[self.current_sheet] = combined_df
                
                for name, df in list(new_sheets.items())[1:]:
                    unique_name = name if name not in self.sheets else f"{name}_uusi"
                    self.sheets[unique_name] = df
            
            
            
           
                
                
            # Päivitetään välilehtivalikko
            sheet_names = list(self.sheets.keys())
            self.sheet_combo["values"] = sheet_names
            
            if len(sheet_names) > 1:
                self.sheet_combo.configure(state="readonly")
            else:
                self.sheet_combo.configure(state="disabled")

            if not append:
                self.current_sheet = sheet_names[0]
                self.sheet_var.set(self.current_sheet)
                self.file_path = path
                self.root.title(f"Spreadsheet Viewer & Editor - {path}")

            self.df = self.sheets[self.current_sheet]
            self.search_var.set("")
            self.populate_tree(self.df)

        except Exception as e:
            messagebox.showerror("Virhe", f"Tiedoston avaaminen epäonnistui:\n{e}")

    def _open_vcard_sheets(self, file_path):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()

        # Yhdistetään taitetut rivit
        unfolded = raw_text.replace("\r\n ", "").replace("\n ", "").replace("\r\n\t", "").replace("\n\t", "")

        all_contacts = []
        current = None
        in_group_section = False
        current_grp = None
        parsed_groups = []

        for line in unfolded.splitlines():
            line = line.strip()
            if not line:
                continue

            upper_line = line.upper()

            if upper_line == "BEGIN:VCARD":
                current = {
                    "Nimi": "", "Etunimi": "", "Sukunimi": "", "Lempinimi": "",
                    "Puhelin": "",
                    "Sähköposti (työ)": "", "Sähköposti (koti)": "", "Sähköposti": "",
                    "Yritys": "",
                    "Osoite (koti)": "", "Osoite (työ)": "", "Osoite": "",
                    "UID": "", "_groups": []
                }
            elif upper_line == "END:VCARD" and current is not None:
                if not current["Nimi"] and (current["Etunimi"] or current["Sukunimi"]):
                    current["Nimi"] = f"{current['Etunimi']} {current['Sukunimi']}".strip()
                all_contacts.append(current)
                current = None

            elif upper_line == "BEGIN:GROUP":
                in_group_section = True
            elif upper_line == "END:GROUP":
                in_group_section = False
            elif in_group_section and upper_line == "BEGIN:GRP":
                current_grp = {"name": "", "members": []}
            elif in_group_section and upper_line == "END:GRP" and current_grp is not None:
                if current_grp["name"]:
                    parsed_groups.append((current_grp["name"], current_grp["members"]))
                current_grp = None

            elif ":" in line:
                key_part, value = line.split(":", 1)
                key_segments = key_part.split(";")
                prop = key_segments[0].split(".")[-1].upper()
                params_upper = ";".join(key_segments[1:]).upper()
                value = value.strip()

                if current is not None:
                    if prop == "FN":
                        current["Nimi"] = value
                    elif prop == "N":
                        parts = value.split(";")
                        if len(parts) > 0:
                            current["Sukunimi"] = parts[0].strip()
                        if len(parts) > 1:
                            current["Etunimi"] = parts[1].strip()
                    elif prop == "NICKNAME":
                        current["Lempinimi"] = value
                    elif prop == "UID":
                        current["UID"] = value
                    elif prop == "TEL":
                        current["Puhelin"] = f"{current['Puhelin']}, {value}".strip(", ") if current["Puhelin"] else value
                    elif prop == "EMAIL":
                        if "WORK" in params_upper:
                            col = "Sähköposti (työ)"
                        elif "HOME" in params_upper:
                            col = "Sähköposti (koti)"
                        else:
                            col = "Sähköposti"
                        current[col] = f"{current[col]}, {value}".strip(", ") if current[col] else value
                    elif prop == "ORG":
                        current["Yritys"] = value.replace(";", " ").strip()
                    
                    
                    
                    elif prop == "ADR":
                        raw_parts = value.split(";")
                        # Otetaan osat indeksistä 2 eteenpäin (katu, kaupunki, maakunta, postinumero, maa)
                        addr_fields = [p.strip() for p in raw_parts[2:7]]
                        while len(addr_fields) < 5:
                            addr_fields.append("")
                        adr_str = " | ".join(addr_fields) if any(addr_fields) else ""

                    
                        if "WORK" in params_upper:
                            col = "Osoite (työ)"
                        elif "HOME" in params_upper:
                            col = "Osoite (koti)"
                        else:
                            col = "Osoite"
                        current[col] = f"{current[col]}; {adr_str}".strip("; ") if current[col] else adr_str
                    elif prop in ("CATEGORIES", "GROUP", "X-GROUP-MEMBERSHIP"):
                        cats = [c.strip() for c in value.replace(";", ",").split(",") if c.strip()]
                        current["_groups"].extend(cats)

                elif current_grp is not None:
                    if prop == "GN":
                        current_grp["name"] = value
                    elif prop == "MEMBER" and value.isdigit():
                        current_grp["members"].append(int(value))

        for grp_name, member_indices in parsed_groups:
            for idx in member_indices:
                if 0 <= idx < len(all_contacts):
                    if grp_name not in all_contacts[idx]["_groups"]:
                        all_contacts[idx]["_groups"].append(grp_name)

        if not all_contacts:
            return {"Yhteystiedot": pd.DataFrame()}

        categorized_contacts = {}
        for contact in all_contacts:
            groups = contact.pop("_groups") or ["Luokittelematon"]
            for grp in groups:
                sheet_name = grp[:31]
                categorized_contacts.setdefault(sheet_name, []).append(contact.copy())

        sheets_dict = {}
        for sheet_name, contact_list in categorized_contacts.items():
            df = pd.DataFrame(contact_list).fillna("")
            df = df.loc[:, (df != "").any(axis=0)]
            sheets_dict[sheet_name] = df.astype(object)

        return sheets_dict


    def populate_tree(self, data):
        self.tree.delete(*self.tree.get_children())
        columns = list(data.columns)
        self.tree["columns"] = columns

        for col in columns:
            heading_text = str(col)
            if getattr(self, "selected_column", None) == col:
                heading_text = f"▶ {col}"
            self.tree.heading(
                col,
                text=heading_text,
            )
            self._fit_column_width(col, data=data)

        self.tree.tag_configure("oddrow", background="#f6f8fa")
        self.tree.tag_configure("evenrow", background="#ffffff")

        for i, (idx, row) in enumerate(data.iterrows()):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            self.tree.insert("", tk.END, iid=str(idx), values=list(row), tags=(tag,))

        self._update_row_numbers()
        self._highlight_selected_column()
        self.root.after(20, self._update_grid_lines)

    
    
    def filter_data(self, *args):
        # Tarkistetaan sarakkeet (len(self.df.columns)), jotta taulukko tyhjenee oikein, jos kaikki sarakkeet poistetaan
        if len(self.df.columns) == 0:
            self.populate_tree(self.df)
            return

        query = self.search_var.get().lower()
        if not query:
            self.populate_tree(self.df)
            return

        mask = self.df.apply(lambda row: row.astype(str).str.lower().str.contains(query, regex=False).any(), axis=1)
        self.populate_tree(self.df[mask])

    def on_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return

        col_idx = int(col_id.replace("#", "")) - 1
        col_name = str(self.df.columns[col_idx])
        col_lower = col_name.lower()
        current_value = str(self.tree.item(row_id, "values")[col_idx])

        if self.current_sheet == "EML viestit":
            is_transposed_body = (
                getattr(self, "_eml_orientation_transposed", False)
                and str(row_id) == "Sisältö"
            )
            is_normal_body = (
                not getattr(self, "_eml_orientation_transposed", False)
                and col_name == "Sisältö"
            )
            if is_transposed_body:
                self.selected_column = col_name
                self.open_eml_body_editor()
                return
            if is_normal_body:
                self.tree.selection_set(row_id)
                self.open_eml_body_editor()
                return

        # Avataan yhdistetty koti + työ -ponnahdusikkuna osoitteille ja sähköposteille
        if "osoite" in col_lower or "address" in col_lower:
            self._open_address_dialog(row_id, col_name)
            return

        if "sähköposti" in col_lower or "email" in col_lower:
            self._open_email_dialog(row_id, col_name)
            return

        # Muiden sarakkeiden suora muokkaus solussa
        x, y, width, height = self.tree.bbox(row_id, col_id)
        entry = ttk.Entry(self.tree)
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus()

        def save_edit(event=None):
            if not entry.winfo_exists():
                return
            self._update_cell_value(row_id, col_idx, entry.get())
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit)
        entry.bind("<Escape>", lambda e: entry.destroy())

    def _apply_row_updates(self, row_id, updates):
        """Tallentaa useamman sarakkeen muutokset kerralla samalle riville."""
        target_idx = int(row_id) if row_id.isdigit() and int(row_id) in self.df.index else row_id
        added_new_col = False

        for col_name, new_val in updates.items():
            if col_name not in self.df.columns:
                if not new_val:
                    continue  # Ei luoda tyhjää uutta saraketta turhaan
                self.df[col_name] = ""
                added_new_col = True

            self.df[col_name] = self.df[col_name].astype(object)
            self.df.at[target_idx, col_name] = new_val

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if added_new_col:
            self.filter_data()
        else:
            values = list(self.tree.item(row_id, "values"))
            for col_name, new_val in updates.items():
                if col_name in self.df.columns:
                    c_idx = list(self.df.columns).index(col_name)
                    values[c_idx] = new_val
                    self._fit_column_width(col_name)
            self.tree.item(row_id, values=values)

    def _open_address_dialog(self, row_id, clicked_col):
        target_idx = int(row_id) if row_id.isdigit() and int(row_id) in self.df.index else row_id

        # Määritetään näytettävät osoiteryhmät (Koti ja Työ aina mukana, Muu jos sarake on olemassa)
        sections = [
            ("Koti", "Osoite (koti)"),
            ("Työ", "Osoite (työ)"),
        ]
        if "Osoite" in self.df.columns or clicked_col == "Osoite":
            sections.append(("Muu", "Osoite"))

        dialog = tk.Toplevel(self.root)
        dialog.title("Muokkaa osoitteita (Koti ja Työ)")
        dialog.geometry(f"{370 * len(sections)}x330")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        fields = ["Katuosoite:", "Kaupunki:", "Maakunta / Osavaltio:", "Postinumero:", "Maa:"]
        section_savers = []

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()] or [""]
            addr_list = [parse_parts(a) for a in raw_addresses]
            current_idx = [0]

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            nav_frame = ttk.Frame(group)
            nav_frame.pack(fill=tk.X, pady=(0, 8))

            addr_combo = ttk.Combobox(nav_frame, state="readonly", width=12)
            addr_combo.pack(side=tk.LEFT)

            form_frame = ttk.Frame(group)
            form_frame.pack(fill=tk.BOTH, expand=True)
            entries = []

            for i, label_text in enumerate(fields):
                ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=3)
                ent = ttk.Entry(form_frame, width=24)
                ent.grid(row=i, column=1, sticky=tk.EW, padx=(8, 0), pady=3)
                entries.append(ent)
            form_frame.columnconfigure(1, weight=1)

            def make_handlers(a_list, c_idx, combo, ents, c_name):
                def save_current():
                    a_list[c_idx[0]] = [e.get().strip() for e in ents]

                def load_fields(idx):
                    c_idx[0] = idx
                    for e, val in zip(ents, a_list[idx]):
                        e.delete(0, tk.END)
                        e.insert(0, val)
                    combo["values"] = [f"Osoite {i + 1}" for i in range(len(a_list))]
                    combo.current(idx)

                def on_combo(event):
                    save_current()
                    load_fields(combo.current())

                def add_addr():
                    save_current()
                    a_list.append(["", "", "", "", ""])
                    load_fields(len(a_list) - 1)

                def del_addr():
                    if len(a_list) <= 1:
                        for e in ents:
                            e.delete(0, tk.END)
                        a_list[0] = ["", "", "", "", ""]
                        return
                    a_list.pop(c_idx[0])
                    load_fields(max(0, c_idx[0] - 1))

                def get_formatted():
                    save_current()
                    formatted = [" | ".join(p) for p in a_list if any(p)]
                    return c_name, "; ".join(formatted)

                combo.bind("<<ComboboxSelected>>", on_combo)
                ttk.Button(nav_frame, text="+ Uusi", width=7, command=add_addr).pack(side=tk.LEFT, padx=(6, 2))
                ttk.Button(nav_frame, text="Poista", width=7, command=del_addr).pack(side=tk.LEFT)
                load_fields(0)
                if c_name == clicked_col:
                    ents[0].focus()
                return get_formatted

            section_savers.append(
                make_handlers(addr_list, current_idx, addr_combo, entries, col_name)
            )

        def on_save():
            updates = dict(saver() for saver in section_savers)
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Tallenna kaikki", command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="Peruuta", command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())
    
    
    def on_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return

        col_idx = int(col_id.replace("#", "")) - 1
        col_name = str(self.df.columns[col_idx])
        col_lower = col_name.lower()
        current_value = str(self.tree.item(row_id, "values")[col_idx])

        if self.current_sheet == "EML viestit":
            is_transposed_body = (
                getattr(self, "_eml_orientation_transposed", False)
                and str(row_id) == "Sisältö"
            )
            is_normal_body = (
                not getattr(self, "_eml_orientation_transposed", False)
                and col_name == "Sisältö"
            )
            if is_transposed_body:
                self.selected_column = col_name
                self.open_eml_body_editor()
                return
            if is_normal_body:
                self.tree.selection_set(row_id)
                self.open_eml_body_editor()
                return

        # Avataan yhdistetty koti + työ -ponnahdusikkuna osoitteille ja sähköposteille
        if "osoite" in col_lower or "address" in col_lower:
            current_value = self.tree.set(row_id, col_name)
            self._open_address_dialog(row_id, col_id, col_name, current_value)
            return

        if "sähköposti" in col_lower or "email" in col_lower:
            current_value = self.tree.set(row_id, col_name, current_value)
            self._open_email_dialog(row_id, col_name)
            return

        # Muiden sarakkeiden suora muokkaus solussa
        x, y, width, height = self.tree.bbox(row_id, col_id)
        entry = ttk.Entry(self.tree)
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, current_value)
        entry.select_range(0, tk.END)
        entry.focus()

        def save_edit(event=None):
            if not entry.winfo_exists():
                return
            self._update_cell_value(row_id, col_idx, entry.get())
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit)
        entry.bind("<Escape>", lambda e: entry.destroy())

    def _apply_row_updates(self, row_id, updates):
        """Tallentaa useamman sarakkeen muutokset kerralla samalle riville."""
        target_idx = int(row_id) if row_id.isdigit() and int(row_id) in self.df.index else row_id
        added_new_col = False

        for col_name, new_val in updates.items():
            if col_name not in self.df.columns:
                if not new_val:
                    continue  # Ei luoda tyhjää uutta saraketta turhaan
                self.df[col_name] = ""
                added_new_col = True

            self.df[col_name] = self.df[col_name].astype(object)
            self.df.at[target_idx, col_name] = new_val

        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if added_new_col:
            self.filter_data()
        else:
            values = list(self.tree.item(row_id, "values"))
            for col_name, new_val in updates.items():
                if col_name in self.df.columns:
                    c_idx = list(self.df.columns).index(col_name)
                    values[c_idx] = new_val
                    self._fit_column_width(col_name)
            self.tree.item(row_id, values=values)

    def _open_address_dialog(self, row_id, clicked_col):
        target_idx = int(row_id) if row_id.isdigit() and int(row_id) in self.df.index else row_id

        # Määritetään näytettävät osoiteryhmät (Koti ja Työ aina mukana, Muu jos sarake on olemassa)
        sections = [
            ("Koti", "Osoite (koti)"),
            ("Työ", "Osoite (työ)"),
        ]
        if "Osoite" in self.df.columns or clicked_col == "Osoite":
            sections.append(("Muu", "Osoite"))

        dialog = tk.Toplevel(self.root)
        dialog.title("Muokkaa osoitteita (Koti ja Työ)")
        dialog.geometry(f"{370 * len(sections)}x330")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        fields = ["Katuosoite:", "Kaupunki:", "Maakunta / Osavaltio:", "Postinumero:", "Maa:"]
        section_savers = []

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()] or [""]
            addr_list = [parse_parts(a) for a in raw_addresses]
            current_idx = [0]

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            nav_frame = ttk.Frame(group)
            nav_frame.pack(fill=tk.X, pady=(0, 8))

            addr_combo = ttk.Combobox(nav_frame, state="readonly", width=12)
            addr_combo.pack(side=tk.LEFT)

            form_frame = ttk.Frame(group)
            form_frame.pack(fill=tk.BOTH, expand=True)
            entries = []

            for i, label_text in enumerate(fields):
                ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=3)
                ent = ttk.Entry(form_frame, width=24)
                ent.grid(row=i, column=1, sticky=tk.EW, padx=(8, 0), pady=3)
                entries.append(ent)
            form_frame.columnconfigure(1, weight=1)

            def make_handlers(a_list, c_idx, combo, ents, c_name):
                def save_current():
                    a_list[c_idx[0]] = [e.get().strip() for e in ents]

                def load_fields(idx):
                    c_idx[0] = idx
                    for e, val in zip(ents, a_list[idx]):
                        e.delete(0, tk.END)
                        e.insert(0, val)
                    combo["values"] = [f"Osoite {i + 1}" for i in range(len(a_list))]
                    combo.current(idx)

                def on_combo(event):
                    save_current()
                    load_fields(combo.current())

                def add_addr():
                    save_current()
                    a_list.append(["", "", "", "", ""])
                    load_fields(len(a_list) - 1)

                def del_addr():
                    if len(a_list) <= 1:
                        for e in ents:
                            e.delete(0, tk.END)
                        a_list[0] = ["", "", "", "", ""]
                        return
                    a_list.pop(c_idx[0])
                    load_fields(max(0, c_idx[0] - 1))

                def get_formatted():
                    save_current()
                    formatted = [" | ".join(p) for p in a_list if any(p)]
                    return c_name, "; ".join(formatted)

                combo.bind("<<ComboboxSelected>>", on_combo)
                ttk.Button(nav_frame, text="+ Uusi", width=7, command=add_addr).pack(side=tk.LEFT, padx=(6, 2))
                ttk.Button(nav_frame, text="Poista", width=7, command=del_addr).pack(side=tk.LEFT)
                load_fields(0)
                if c_name == clicked_col:
                    ents[0].focus()
                return get_formatted

            section_savers.append(
                make_handlers(addr_list, current_idx, addr_combo, entries, col_name)
            )

        def on_save():
            updates = dict(saver() for saver in section_savers)
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Tallenna kaikki", command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="Peruuta", command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())



    def _update_cell_value(self, row_id, col_idx, new_val):
        values = list(self.tree.item(row_id, "values"))
        values[col_idx] = new_val
        self.tree.item(row_id, values=values)

        target_idx = int(row_id) if row_id.isdigit() and int(row_id) in self.df.index else row_id
        col_name = self.df.columns[col_idx]

        self.df[col_name] = self.df[col_name].astype(object)
        self.df.at[target_idx, col_name] = new_val
        if self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        self._fit_column_width(col_name)

    def _open_address_dialog(self, row_id, col_idx, col_name, current_value):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Muokkaa: {col_name}")
        dialog.geometry("430x310")
        dialog.transient(self.root)
        dialog.grab_set()

        # Pilkotaan mahdolliset useammat osoitteet (erotin ';')
        raw_addresses = [a.strip() for a in current_value.split(";") if a.strip()]
        if not raw_addresses:
            raw_addresses = [""]

        def parse_parts(adr_str):
            parts = [p.strip() for p in adr_str.split("|")]
            if len(parts) == 1 and parts[0]:
                return [parts[0], "", "", "", ""]
            while len(parts) < 5:
                parts.append("")
            return parts[:5]

        addr_list = [parse_parts(a) for a in raw_addresses]
        current_idx = [0]

        # Yläpalkki useamman osoitteen valintaan
        nav_frame = ttk.Frame(dialog, padding=(15, 10, 15, 5))
        nav_frame.pack(fill=tk.X)

        addr_combo = ttk.Combobox(nav_frame, state="readonly", width=22)
        addr_combo.pack(side=tk.LEFT)

        fields = ["Katuosoite:", "Kaupunki:", "Maakunta / Osavaltio:", "Postinumero:", "Maa:"]
        entries = []

        form_frame = ttk.Frame(dialog, padding=(15, 5, 15, 10))
        form_frame.pack(fill=tk.BOTH, expand=True)

        for i, label_text in enumerate(fields):
            ttk.Label(form_frame, text=label_text).grid(row=i, column=0, sticky=tk.W, pady=4)
            ent = ttk.Entry(form_frame, width=32)
            ent.grid(row=i, column=1, sticky=tk.EW, padx=(10, 0), pady=4)
            entries.append(ent)
        form_frame.columnconfigure(1, weight=1)

        def save_current_fields():
            addr_list[current_idx[0]] = [ent.get().strip() for ent in entries]

        def load_fields(idx):
            current_idx[0] = idx
            values = addr_list[idx]
            for ent, val in zip(entries, values):
                ent.delete(0, tk.END)
                ent.insert(0, val)
            addr_combo["values"] = [f"Osoite {i + 1}" for i in range(len(addr_list))]
            addr_combo.current(idx)

        def on_combo_change(event):
            save_current_fields()
            load_fields(addr_combo.current())

        def add_address():
            save_current_fields()
            addr_list.append(["", "", "", "", ""])
            load_fields(len(addr_list) - 1)

        def remove_address():
            if len(addr_list) <= 1:
                for ent in entries:
                    ent.delete(0, tk.END)
                addr_list[0] = ["", "", "", "", ""]
                return
            addr_list.pop(current_idx[0])
            load_fields(max(0, current_idx[0] - 1))

        addr_combo.bind("<<ComboboxSelected>>", on_combo_change)
        ttk.Button(nav_frame, text="+ Lisää uusi", command=add_address).pack(side=tk.LEFT, padx=(8, 4))
        ttk.Button(nav_frame, text="Poista", command=remove_address).pack(side=tk.LEFT)

        def on_save():
            save_current_fields()
            formatted_addresses = []
            for parts in addr_list:
                if any(parts):
                    # Säilytetään 5-osainen rakenne vCard-tallennusta varten
                    formatted_addresses.append(" | ".join(parts))
            final_str = "; ".join(formatted_addresses)
            self._update_cell_value(row_id, col_idx, final_str)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 15))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Tallenna", command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="Peruuta", command=dialog.destroy).pack(side=tk.RIGHT)

        load_fields(0)
        entries[0].focus()
        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())

    def _open_email_dialog(self, row_id, clicked_col):
        row_id_str = str(row_id)
        target_idx = int(row_id_str) if row_id_str.isdigit() and int(row_id_str) in self.df.index else row_id

        sections = [
            ("Koti", "Sähköposti (koti)"),
            ("Työ", "Sähköposti (työ)"),
        ]
        if "Sähköposti" in self.df.columns or clicked_col == "Sähköposti":
            sections.append(("Muu", "Sähköposti"))

        dialog = tk.Toplevel(self.root)
        dialog.title("Muokkaa sähköposteja")
        dialog.geometry(f"{340 * len(sections)}x320")
        dialog.transient(self.root)
        dialog.grab_set()

        container = ttk.Frame(dialog, padding=10)
        container.pack(fill=tk.BOTH, expand=True)
        container.rowconfigure(0, weight=1)

        def make_email_section(grp, l_frame, c_name, init_val):
            e_rows = []

            def add_row(val=""):
                row_f = ttk.Frame(l_frame)
                row_f.pack(fill=tk.X, pady=3)
                ent = ttk.Entry(row_f)
                ent.pack(side=tk.LEFT, fill=tk.X, expand=True)
                ent.insert(0, val)

                def remove_this():
                    row_f.destroy()
                    e_rows.remove(ent)

                ttk.Button(row_f, text="Poista", width=7, command=remove_this).pack(side=tk.LEFT, padx=(5, 0))
                e_rows.append(ent)
                return ent

            existing = [e.strip() for e in init_val.split(",") if e.strip()]
            first_ent = None
            if existing:
                for i, em in enumerate(existing):
                    ent = add_row(em)
                    if i == 0:
                        first_ent = ent
            else:
                first_ent = add_row("")

            if c_name == clicked_col and first_ent:
                first_ent.focus()

            ttk.Button(
                grp,
                text="+ Lisää sähköposti",
                command=lambda: add_row("").focus()
            ).pack(anchor=tk.W, pady=(8, 0))

            def get_formatted():
                cleaned = [e.get().strip() for e in e_rows if e.get().strip()]
                return c_name, ", ".join(cleaned)

            return get_formatted

        # Luodaan osiot silmukassa
        section_savers = []
        for col_pos, (title, col_name) in enumerate(sections):
            current_value = str(self.df.at[target_idx, col_name]) if col_name in self.df.columns else ""
            if current_value.lower() == "nan":
                current_value = ""

            group = ttk.LabelFrame(container, text=f" {title} ({col_name}) ", padding=10)
            group.grid(row=0, column=col_pos, sticky="nsew", padx=6)
            container.columnconfigure(col_pos, weight=1)

            list_frame = ttk.Frame(group)
            list_frame.pack(fill=tk.BOTH, expand=True)

            saver = make_email_section(group, list_frame, col_name, current_value)
            section_savers.append(saver)

        def save_and_close():
            updates = {get_data()[0]: get_data()[1] for get_data in section_savers}
            self._apply_row_updates(row_id, updates)
            dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(10, 0, 10, 10))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Tallenna", command=save_and_close).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="Peruuta", command=dialog.destroy).pack(side=tk.RIGHT)


    '''
    def on_save():
        updates = dict(saver() for saver in section_savers)
        self._apply_row_updates(row_id, updates)
        dialog.destroy()

        btn_frame = ttk.Frame(dialog, padding=(15, 5, 15, 12))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Tallenna kaikki", command=on_save).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btn_frame, text="Peruuta", command=dialog.destroy).pack(side=tk.RIGHT)

        dialog.bind("<Return>", lambda e: on_save())
        dialog.bind("<Escape>", lambda e: dialog.destroy())

    '''
    def on_right_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "heading":
            col_id = self.tree.identify_column(event.x)
            col_idx = int(col_id.replace("#", "")) - 1
            
            if 0 <= col_idx < len(self.df.columns):
                col_name = self.df.columns[col_idx]
                insert_at = (
                    self.selected_column
                    if self.selected_column in self.df.columns
                    else col_name
                )
                
                menu = tk.Menu(self.root, tearoff=0)
                menu.add_command(
                    label=f"Lisää sarake kohtaan '{insert_at}'",
                    command=lambda c=insert_at: self.add_empty_column(at_column=c)
                )
                menu.add_separator()
                menu.add_command(
                    label=f"Lajittele A-Ö: '{col_name}'",
                    command=lambda: self._sort_by_column(col_name, descending=False)
                )
                menu.add_command(
                    label=f"Lajittele Ö-A: '{col_name}'",
                    command=lambda: self._sort_by_column(col_name, descending=True)
                )
                menu.add_separator()
                menu.add_command(
                    label=f"Poista sarake '{col_name}'",
                    command=lambda: self.delete_column(col_name)
                )
                menu.tk_popup(event.x_root, event.y_root)
        elif region in ("cell", "tree"):
            row_id = self.tree.identify_row(event.y)
            if not row_id:
                return

            self.tree.selection_set(row_id)
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(
                label="Lisää rivi tähän kohtaan",
                command=self.add_empty_row,
            )
            menu.add_command(
                label="Poista rivi",
                command=lambda: self.delete_row(row_id),
            )
            menu.tk_popup(event.x_root, event.y_root)

    def delete_column(self, col_name):
        if col_name not in self.df.columns:
            return

        confirm = messagebox.askyesno(
            "Vahvista poisto",
            f"Haluatko varmasti poistaa sarakkeen '{col_name}'?"
        )

        if confirm:
            self.df.drop(columns=[col_name], inplace=True)
            if self.current_sheet in self.sheets:
                self.sheets[self.current_sheet] = self.df
            self.filter_data()

    def _get_export_df(self):
        """Palauttaa DataFramena vain ne rivit, jotka ovat parhaillaan näkyvissä (haetut)."""
        # Vaihtoehto A: Jos käytät erillistä filtered_df-muuttujaa hakua varten
        if hasattr(self, "filtered_df") and self.filtered_df is not None:
            return self.filtered_df.copy()

        # Vaihtoehto B: Jos käytät Tkinterin ttk.Treeview-komponenttia (esim. self.tree)
        if hasattr(self, "tree"):
            visible_rows = [self.tree.item(item)["values"] for item in self.tree.get_children()]
            columns = list(self.df.columns) if self.df is not None else self.tree["columns"]
            return pd.DataFrame(visible_rows, columns=columns)

        # Oletus: palautetaan koko aktiivinen taulukko
        return self.df.copy() if self.df is not None else pd.DataFrame()

    def save_file(self):
        # Haetaan vain parhaillaan näkyvät (suodatetut) rivit
        export_df = self._get_export_df()

        search_active = bool(
            getattr(self, "search_var", None)
            and self.search_var.get().strip()
        )

        if self.current_sheet and self.current_sheet in self.sheets:
            self.sheets[self.current_sheet] = self.df

        if search_active:
            if export_df is None or export_df.empty:
                messagebox.showwarning("Huomio", "Ei tallennettavaa dataa (hakutulos on tyhjä).")
                return
        elif not getattr(self, "sheets", None):
            messagebox.showwarning("Huomio", "Ei tallennettavaa dataa (hakutulos on tyhjä).")
            return

        # Kysytään vahvistus, jos suodatus on päällä (näkyvissä vähemmän rivejä kuin koko taulukossa)
        if getattr(self, "current_sheet", None) == "EML viestit":
            is_filtered = (
                self.search_var.get().strip() != ""
                and len(export_df) < len(self.df)
            )
        else:
            is_filtered = self.df is not None and len(export_df) < len(self.df)
        if is_filtered:
            if getattr(self, "current_sheet", None) == "EML viestit":
                filter_message = (
                    f"Tallennetaanko vain haetut EML-tietueet "
                    f"({len(export_df)} / {len(self.df)} kpl)?"
                )
            else:
                filter_message = (
                    f"Tallennetaanko vain haetut rivit "
                    f"({len(export_df)} / {len(self.df)} kpl)?"
                )
            ok = messagebox.askyesno(
                "Haku aktiivinen",
                filter_message,
            )
            if not ok:
                return

        selected_filter = tk.StringVar()
        file_path = filedialog.asksaveasfilename(
            title="Tallenna haetut tiedot",
            defaultextension=".ods",
            typevariable=selected_filter,
            filetypes=[
                ("LibreOffice Calc (*.ods)", "*.ods"),
                ("Excel-työkirja (*.xlsx)", "*.xlsx"),
                ("Puhelimen varmuuskopio (*.ba2)", "*.ba2"),
                ("vCard 3.0 -yhteystiedot (*.vcf)", "*.vcf"),
                ("vCard 4.0 -yhteystiedot (*.vcf)", "*.vcf"),
                ("Python-lista (*.py)", "*.py"),
                ("Tekstitietokanta (|-erotin)", "*.txt"),
                ("CSV-tiedosto (puolipiste)", "*.csv"),
                ("JSON-tietokanta", "*.json"),
                ("XML-tietokanta (*.xml)", "*.xml"),
                ("Kaikki tiedostot", "*.*")
            ]
        )

        if not file_path:
            return

        try:
            ext = file_path.lower()
            include_header = self.has_header_var.get()
            if getattr(self, "current_sheet", None) == "EML viestit":
                include_header = True

            # Varoitus, jos suodatus on päällä ja käyttäjä tallentaa monivälilehtiseen muotoon
            ''''
            if len(self.sheets) > 1 and ext.endswith((".xlsx", ".ods")):
                ok = messagebox.askyesno(
                    "Huomio",
                    "Koska tallennat haetut tulokset, tiedostoon tallennetaan vain "
                    "tämän välilehden hakutulokset (muita välilehtiä ei sisällytetä).\nJatketaanko?"
                )
                if not ok:
                    return
            '''
            if ext.endswith((".vcf", ".ba2")):
                if ext.endswith(".ba2"):
                    vcard_ver = "2.1"
                else:
                    filter_text = selected_filter.get()
                    if "4.0" in filter_text:
                        vcard_ver = "4.0"
                    elif "3.0" in filter_text:
                        vcard_ver = "3.0"
                    else:
                        is_v4 = messagebox.askyesno("vCard-versio", "Tallennetaanko muodossa vCard 4.0?\n(Ei = vCard 3.0)")
                        vcard_ver = "4.0" if is_v4 else "3.0"
                # Huom: Välitä export_df metodille, jos se tukee sitä, tai päivitä tilapäisesti
                self._save_as_vcard(file_path, version=vcard_ver, df=export_df)

            elif ext.endswith(".py"):
                data_list = export_df.values.tolist()
                if include_header:
                    data_list.insert(0, export_df.columns.tolist())

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write("# Automaattisesti tallennettu taulukko Python-listana\n")
                    f.write("data = " + pprint.pformat(data_list, indent=4, width=100) + "\n")

            elif ext.endswith(".txt"):
                export_df.to_csv(file_path, sep="|", index=False, header=include_header, encoding="utf-8")

            elif ext.endswith(".json"):
                orient_mode = "records" if include_header else "values"
                export_df.to_json(file_path, orient=orient_mode, force_ascii=False, indent=4)

            elif ext.endswith(".xml"):
                xml_df = export_df.copy()
                if include_header:
                    cleaned_cols = []
                    used_cols = set()
                    for i, col in enumerate(xml_df.columns):
                        clean = re.sub(r'\W+', '_', str(col)).strip('_') or f"sarake_{i+1}"
                        if clean.isdigit():
                            clean = f"col_{clean}"
                        orig = clean
                        counter = 1
                        while clean in used_cols:
                            clean = f"{orig}_{counter}"
                            counter += 1
                        used_cols.add(clean)
                        cleaned_cols.append(clean)
                    xml_df.columns = cleaned_cols
                else:
                    xml_df.columns = [f"sarake_{i+1}" for i in range(len(xml_df.columns))]

                xml_df.to_xml(
                    file_path,
                    index=False,
                    root_name="taulukko",
                    row_name="rivi",
                    xml_declaration=True,
                    encoding="utf-8",
                    parser="etree"
                )

            elif ext.endswith(".csv"):
                export_df.to_csv(file_path, sep=";", index=False, header=include_header, encoding="utf-8-sig")

            elif ext.endswith((".xlsx", ".ods")):
                engine = "openpyxl" if ext.endswith(".xlsx") else "odf"

                if search_active:
                    sheets_to_save = {
                        str(self.current_sheet or "Haetut"): export_df.copy()
                    }
                else:
                    sheets_to_save = {
                        str(name): sheet_df.copy()
                        for name, sheet_df in self.sheets.items()
                    }

                with pd.ExcelWriter(file_path, engine=engine) as writer:
                    used_names = set()
                    for sheet_index, (source_name, sheet_df) in enumerate(sheets_to_save.items()):
                        sheet_name = re.sub(
                            r'[\\/*?:\[\]]',
                            '_',
                            str(source_name or f"Taulukko {sheet_index + 1}")
                        ).strip()[:28] or f"Taulukko {sheet_index + 1}"

                        unique_name = sheet_name
                        suffix_number = 2
                        while unique_name.lower() in {name.lower() for name in used_names}:
                            suffix = f"_{suffix_number}"
                            unique_name = f"{sheet_name[:28-len(suffix)]}{suffix}"
                            suffix_number += 1
                        used_names.add(unique_name)

                        sheet_df.to_excel(
                            writer,
                            sheet_name=unique_name,
                            index=False,
                            header=include_header
                        )

                        if source_name == "EML viestit" and engine == "openpyxl":
                            worksheet = writer.sheets[unique_name]
                            worksheet.freeze_panes = "A2" if include_header else None
                            worksheet.auto_filter.ref = worksheet.dimensions
                            try:
                                from openpyxl.styles import Alignment
                            except ImportError:
                                Alignment = None

                            for column_cells in worksheet.columns:
                                column_letter = column_cells[0].column_letter
                                header_value = str(column_cells[0].value or "")
                                if header_value == "Sisältö":
                                    width = 60
                                    if Alignment is not None:
                                        for cell in column_cells:
                                            cell.alignment = Alignment(
                                                vertical="top",
                                                wrap_text=True,
                                            )
                                elif header_value == "EML tietue":
                                    width = 28
                                elif header_value == "Tiedosto":
                                    width = 45
                                elif header_value == "Liitteet":
                                    width = 30
                                else:
                                    width = min(
                                        45,
                                        max(
                                            12,
                                            max(len(str(cell.value or "")) for cell in column_cells) + 2,
                                        ),
                                    )
                                worksheet.column_dimensions[column_letter].width = width
            else:
                messagebox.showerror("Virhe", "Tuntematon tiedostopääte.")
                return

            if ext.endswith((".xlsx", ".ods")):
                if search_active:
                    saved_sheet_count = 1
                    saved_row_count = len(export_df)
                else:
                    saved_sheet_count = len(sheets_to_save)
                    saved_row_count = sum(len(sheet_df) for sheet_df in sheets_to_save.values())
                messagebox.showinfo(
                    "Valmis",
                    f"{saved_sheet_count} taulukkoa ({saved_row_count} riviä) tallennettu:\n{file_path}",
                )
            else:
                messagebox.showinfo(
                    "Valmis",
                    f"Haetut tiedot ({len(export_df)} riviä) tallennettu:\n{file_path}",
                )

        except Exception as e:
            messagebox.showerror("Virhe", f"Tallennus epäonnistui:\n{e}")

    def _save_as_vcard(self, file_path, version="3.0", df=None):
        is_ba2 = (version == "2.1")
        merged_contacts = {}
        group_members = {}
        output_blocks = []

        def format_adr_value(adr_text):
            # Palauttaa "katu | kau | kun | posti | maa" -> ";;katu;kau;kun;posti;maa"
            parts = [p.strip() for p in adr_text.split("|")]
            if len(parts) == 5:
                return f";;{';'.join(parts)}"
            return f";;{adr_text};;;;"

        source_sheets = [(self.current_sheet or "Yhteystiedot", df)] if df is not None else list(self.sheets.items())
        for sheet_name, sheet_df in source_sheets:
            if sheet_df is None or sheet_df.empty:
                continue

            for _, row in sheet_df.iterrows():
                full_name = str(row.get("Nimi", "")).strip()
                first = str(row.get("Etunimi", "")).strip()
                last = str(row.get("Sukunimi", "")).strip()
                nickname = str(row.get("Lempinimi", "")).strip()
                uid = str(row.get("UID", "")).strip()

                if not full_name and (first or last):
                    full_name = f"{first} {last}".strip()
                elif full_name and not (first or last):
                    parts = full_name.split(" ", 1)
                    first = parts[0]
                    last = parts[1] if len(parts) > 1 else ""

                phone = str(row.get("Puhelin", "")).strip()
                email_work = str(row.get("Sähköposti (työ)", "")).strip()
                email_home = str(row.get("Sähköposti (koti)", "")).strip()
                email_other = str(row.get("Sähköposti", "")).strip()
                org = str(row.get("Yritys", "")).strip()
                adr_home = str(row.get("Osoite (koti)", "")).strip()
                adr_work = str(row.get("Osoite (työ)", "")).strip()
                adr_other = str(row.get("Osoite", "")).strip()

                if not any([full_name, first, last, nickname, phone, email_work, email_home, email_other, org, adr_home, adr_work, adr_other]):
                    continue

                contact_key = uid if uid else (full_name.lower(), phone, email_work, email_home, email_other)

                if contact_key not in merged_contacts:
                    merged_contacts[contact_key] = {
                        "full_name": full_name, "first": first, "last": last,
                        "nickname": nickname, "uid": uid, "phone": phone,
                        "email_work": email_work, "email_home": email_home, "email_other": email_other,
                        "org": org, "adr_home": adr_home, "adr_work": adr_work, "adr_other": adr_other,
                        "categories": []
                    }

                if sheet_name not in ("Luokittelematon", "Yhteystiedot", "Taulukko 1"):
                    if sheet_name not in merged_contacts[contact_key]["categories"]:
                        merged_contacts[contact_key]["categories"].append(sheet_name)

        for idx, data in enumerate(merged_contacts.values()):
            lines = [
                "BEGIN:VCARD",
                f"VERSION:{version}",
                f"N:{data['last']};{data['first']};;;",
                f"FN:{data['full_name']}"
            ]

            if data["nickname"]:
                lines.append(f"NICKNAME:{data['nickname']}")

            if data["categories"]:
                if not is_ba2:
                    lines.append(f"CATEGORIES:{','.join(data['categories'])}")
                for grp in data["categories"]:
                    group_members.setdefault(grp, []).append(idx)

            if data["org"]:
                lines.append(f"ORG:{data['org']}")

            if data["phone"]:
                for p in [num.strip() for num in data["phone"].split(",") if num.strip()]:
                    if is_ba2:
                        lines.append(f"TEL;CELL:{p}")
                    elif version == "4.0":
                        lines.append(f"TEL;TYPE=cell:{p}")
                    else:
                        lines.append(f"TEL;TYPE=CELL:{p}")

            # Sähköpostit tyypeittäin
            for em in [m.strip() for m in data["email_work"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET;WORK:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL;TYPE=work:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET,WORK:{em}")

            for em in [m.strip() for m in data["email_home"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET;HOME:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL;TYPE=home:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET,HOME:{em}")

            for em in [m.strip() for m in data["email_other"].split(",") if m.strip()]:
                if is_ba2:
                    lines.append(f"EMAIL;INTERNET:{em}")
                elif version == "4.0":
                    lines.append(f"EMAIL:{em}")
                else:
                    lines.append(f"EMAIL;TYPE=INTERNET:{em}")

            # Osoitteet tyypeittäin
            for adr_field, type_lower, type_upper in [
                ("adr_home", "home", "HOME"),
                ("adr_work", "work", "WORK"),
                ("adr_other", "home", "HOME"),
            ]:
                if data[adr_field]:
                    for single_adr in [a.strip() for a in data[adr_field].split(";") if a.strip()]:
                        formatted = format_adr_value(single_adr)
                        if is_ba2:
                            lines.append(f"ADR;{type_upper}:{formatted}")
                        elif version == "4.0":
                            lines.append(f"ADR;TYPE={type_lower}:{formatted}")
                        else:
                            lines.append(f"ADR;TYPE={type_upper}:{formatted}")

            if data["uid"] and not is_ba2:
                lines.append(f"UID:{data['uid']}")

            lines.append("END:VCARD")
            output_blocks.append("\n".join(lines))

        if is_ba2 and group_members:
            grp_lines = ["BEGIN:GROUP"]
            for grp_name, members in group_members.items():
                grp_lines.append("BEGIN:GRP")
                grp_lines.append(f"GN:{grp_name}")
                for m_idx in members:
                    grp_lines.append(f"MEMBER:{m_idx}")
                grp_lines.append("END:GRP")
            grp_lines.append("END:GROUP")
            output_blocks.append("\n".join(grp_lines))

        with open(file_path, "w", encoding="utf-8", newline="\r\n") as f:
            f.write("\r\n".join(output_blocks) + "\r\n")


if __name__ == "__main__":

    root = tk.Tk()
    app = ODSViewerApp(root)
    if len(sys.argv) > 1:
        app.open_file(sys.argv[1]) 
    
    #if os.path.exists("data4.ods"):
    #    app.open_file("data4.ods")
    '''
    taulukko7=["Sarake A", "Sarake B", "Sarake C"]
    taulukko6=[[12, 23, 21], [55, 11, 89]]
    if not os.path.exists("data7.ods"):
        # Luodaan esimerkkidata, jos tiedostoa ei ole
        app.has_header_var.set(False)
        app.df = pd.DataFrame(taulukko6, columns=taulukko7)
        app.populate_tree(app.df)
    
    if  os.path.exists("data.ods"):
        app.open_file("data.ods")
        with open("te.txt","w") as fil:
            fil.write(str(app.df.shape))
    '''
    #root.title("Window With Icon")
    #root.geometry("300x200")
    # Load the image file from disk.
    icon = tk.PhotoImage(file="y:/dev/tes.png")
    # Set it as the window icon.
    root.iconphoto(True, icon)
    root.mainloop()