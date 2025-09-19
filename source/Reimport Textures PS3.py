import os
import io
import struct
import threading
import time
from functools import partial
import tkinter as tk
from tkinter import filedialog, font, ttk, Menu, scrolledtext
from tkinter import StringVar, IntVar, BooleanVar
from PIL import Image, ImageTk
import numpy as np
import webbrowser # Added for link label

# --- Original Constants ---
CG_TEX_SZ = 0x00
CG_TEX_LN = 0x20
CG_TEX_NR = 0x00
CG_TEX_UN = 0x40

CG_TEX_B8 = 0x81
CG_TEX_A1R5G5B5 = 0x82
CG_TEX_A4R4G4B4 = 0x83
CG_TEX_R5G6B5 = 0x84
CG_TEX_A8R8G8B8 = 0x85
CG_TEX_COMPRESSED_DXT1 = 0x86
CG_TEX_COMPRESSED_DXT23 = 0x87
CG_TEX_COMPRESSED_DXT45 = 0x88
CG_TEX_G8B8 = 0x8B
CG_TEX_COMPRESSED_B8R8_G8R8 = 0x8D
CG_TEX_COMPRESSED_R8B8_R8G8 = 0x8E
CG_TEX_R6G5B5 = 0x8F
CG_TEX_DEPTH24_D8 = 0x90
CG_TEX_DEPTH24_D8_FLOAT = 0x91
CG_TEX_DEPTH16 = 0x92
CG_TEX_DEPTH16_FLOAT = 0x93
CG_TEX_X16 = 0x94
CG_TEX_Y16_X16 = 0x95
CG_TEX_R5G5B5A1 = 0x97
CG_TEX_COMPRESSED_HILO8 = 0x98
CG_TEX_COMPRESSED_HILO_S8 = 0x99
CG_TEX_ARGB32 = 0xA5
CG_TEX_W16_Z16_Y16_X16_FLOAT = 0x9A
CG_TEX_W32_Z32_Y32_X32_FLOAT = 0x9B
CG_TEX_X32_FLOAT = 0x9C
CG_TEX_D1R5G5B5 = 0x9D
CG_TEX_D8R8G8B8 = 0x9E
CG_TEX_Y16_X16_FLOAT = 0x9F

FORMAT_MAPPING = {
    'A8R8G8B8': CG_TEX_A8R8G8B8,
    'DXT1': CG_TEX_COMPRESSED_DXT1,
    'DXT2': CG_TEX_COMPRESSED_DXT23,
    'DXT3': CG_TEX_COMPRESSED_DXT23,
    'DXT4': CG_TEX_COMPRESSED_DXT45,
    'DXT5': CG_TEX_COMPRESSED_DXT45,
    'R5G6B5': CG_TEX_R5G6B5,
    'R6G5B5': CG_TEX_R6G5B5,
    'R5G5B5A1': CG_TEX_R5G5B5A1,
    'A1R5G5B5': CG_TEX_A1R5G5B5,
    'D8R8G8B8': CG_TEX_D8R8G8B8,
    'B8': CG_TEX_B8,
    'A4R4G4B4': CG_TEX_A4R4G4B4,
    'G8B8': CG_TEX_G8B8,
    'B8R8_G8R8': CG_TEX_COMPRESSED_B8R8_G8R8,
    'R8B8_R8G8': CG_TEX_COMPRESSED_R8B8_R8G8,
    'DEPTH24_D8': CG_TEX_DEPTH24_D8,
    'DEPTH24_D8_FLOAT': CG_TEX_DEPTH24_D8_FLOAT,
    'DEPTH16': CG_TEX_DEPTH16,
    'DEPTH16_FLOAT': CG_TEX_DEPTH16_FLOAT,
    'X16': CG_TEX_X16,
    'Y16_X16': CG_TEX_Y16_X16,
    'HILO8': CG_TEX_COMPRESSED_HILO8,
    'HILO_S8': CG_TEX_COMPRESSED_HILO_S8,
    'ARGB32': CG_TEX_ARGB32,
    'W16_Z16_Y16_X16_FLOAT': CG_TEX_W16_Z16_Y16_X16_FLOAT,
    'W32_Z32_Y32_X32_FLOAT': CG_TEX_W32_Z32_Y32_X32_FLOAT,
    'X32_FLOAT': CG_TEX_X32_FLOAT,
    'D1R5G5B5': CG_TEX_D1R5G5B5,
    'Y16_X16_FLOAT': CG_TEX_Y16_X16_FLOAT,
}


def encode_a8r8g8b8(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        if not use_alpha:
            a = 255
        data.extend([a, r, g, b])
    return bytes(data)

def encode_rgb565(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        r5 = (r >> 3) & 0x1F
        g6 = (g >> 2) & 0x3F
        b5 = (b >> 3) & 0x1F
        val = (r5 << 11) | (g6 << 5) | b5
        data.extend(struct.pack(">H", val))
    return bytes(data)

def encode_a4r4g4b4(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        if not use_alpha:
            a = 255
        a4 = (a >> 4) & 0xF
        r4 = (r >> 4) & 0xF
        g4 = (g >> 4) & 0xF
        b4 = (b >> 4) & 0xF
        val = (a4 << 12) | (r4 << 8) | (g4 << 4) | b4
        data.extend(struct.pack(">H", val))
    return bytes(data)

def encode_r5g5b5a1(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        r5 = (r >> 3) & 0x1F
        g5 = (g >> 3) & 0x1F
        b5 = (b >> 3) & 0x1F
        a1 = 1 if (use_alpha and a > 127) else 0
        val = (r5 << 11) | (g5 << 6) | (b5 << 1) | a1
        data.extend(struct.pack(">H", val))
    return bytes(data)

def encode_a1r5g5b5(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        a1 = 1 if (use_alpha and a > 127) else 0
        r5 = (r >> 3) & 0x1F
        g5 = (g >> 3) & 0x1F
        b5 = (b >> 3) & 0x1F
        val = (a1 << 15) | (r5 << 10) | (g5 << 5) | b5
        data.extend(struct.pack(">H", val))
    return bytes(data)

def encode_b8(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        # Convert to grayscale
        gray = int(0.299 * r + 0.587 * g + 0.114 * b)
        data.append(gray)
    return bytes(data)

def encode_g8b8(pixels, use_alpha=True):
    data = bytearray()
    for r, g, b, a in pixels:
        data.extend([g, b])
    return bytes(data)

def encode_linear(pixels, fmt, use_alpha=True, endian='>'):
    if fmt in ('RGBA8', 'A8R8G8B8'):
        return encode_a8r8g8b8(pixels, use_alpha)
    elif fmt == 'RGB565' or fmt == 'R5G6B5':
        return encode_rgb565(pixels, use_alpha)
    elif fmt == 'A4R4G4B4':
        return encode_a4r4g4b4(pixels, use_alpha)
    elif fmt == 'R5G5B5A1':
        return encode_r5g5b5a1(pixels, use_alpha)
    elif fmt == 'A1R5G5B5':
        return encode_a1r5g5b5(pixels, use_alpha)
    elif fmt == 'B8':
        return encode_b8(pixels, use_alpha)
    elif fmt == 'G8B8':
        return encode_g8b8(pixels, use_alpha)
    # --- MODIFICADO: Captura todos los formatos DXT y retorna None ---
    elif fmt.startswith('DXT'):
        # Return None to signal that linear encoding should not be used.
        return None
    # -----------------------------------------------------------------
    else:
        
        return encode_a8r8g8b8(pixels, use_alpha)

def morton2d(x, y, bits):
    m = 0
    for i in range(bits):
        m |= ((x >> i) & 1) << (2 * i)
        m |= ((y >> i) & 1) << (2 * i + 1)
    return m

def bit_reverse(v, bits):
    r = 0
    for i in range(bits):
        r = (r << 1) | ((v >> i) & 1)
    return r

def swizzle_pixels_morton(img, mode='SZ'):
    w, h = img.size
    maxdim = max(w-1, h-1)
    bits = maxdim.bit_length() or 1
    src = img.load()
    out = Image.new('RGBA', (w, h))
    out_px = out.load()
    
    for y in range(h):
        for x in range(w):
            if mode == 'LN' or mode == 'NORMAL' or mode == 'Disabled':
                dx, dy = x, y
            elif mode == 'SZ':
                m = morton2d(x, y, bits)
                dx = m % w
                dy = m // w
            elif mode == 'NR':
                rx = bit_reverse(x, bits)
                ry = bit_reverse(y, bits)
                m = morton2d(rx, ry, bits)
                dx = m % w
                dy = m // w
            elif mode == 'UN':
                m = 0
                for i in range(bits):
                    xb = (x >> i) & 1
                    yb = (y >> i) & 1
                    if i % 2 == 0:
                        m |= xb << (2 * i)
                        m |= yb << (2 * i + 1)
                    else:
                        m |= yb << (2 * i)
                        m |= xb << (2 * i + 1)
                dx = m % w
                dy = m // w
            else:
                dx, dy = x, y
            
            if dx < w and dy < h:
                out_px[dx, dy] = src[x, y]
    
    return out

def reorder_dxt_blocks_variant(data, width, height, fmt, mode='SZ'):
    block_w = (width + 3) // 4
    block_h = (height + 3) // 4
    total = block_w * block_h
    block_size = 8 if fmt == 'DXT1' else 16

    blocks = [
        data[i*block_size:(i+1)*block_size]
        for i in range(total)
        if (i+1)*block_size <= len(data)
    ]

    new_blocks = [None] * total
    bits = max(block_w, block_h).bit_length()

    for y in range(block_h):
        for x in range(block_w):
            idx = y * block_w + x
            if mode == 'SZ':    
                dst = morton2d(x, y, bits)
            elif mode == 'LN':    
                dst = idx
            elif mode == 'NR':    
                dst = bit_reverse(morton2d(x, y, bits), bits*2)
            elif mode == 'UN':    
                dst = (x << bits) | y
            elif mode == 'Disabled':
                dst = idx
            else:
                dst = idx
            if dst < total and idx < len(blocks):
                new_blocks[dst] = blocks[idx]

    return b''.join([b for b in new_blocks if b is not None])

class ThemeManager:
    themes = {
        'Dark Blue': {
            'bg': '#161616', 'panel': '#1f1f1f', 'fg': '#e6e6e6', 'accent': '#3a7bd5', 'button_bg': '#3a7bd5'
        },
        'Solarized Dark': {
            'bg': '#002b36', 'panel': '#073642', 'fg': '#839496', 'accent': '#268bd2', 'button_bg': '#268bd2'
        },
        'Monokai': {
            'bg': '#272822', 'panel': '#3e3d32', 'fg': '#f8f8f2', 'accent': '#ae81ff', 'button_bg': '#ae81ff'
        },
        'Matrix': {
            'bg': '#000000', 'panel': '#0c0c0c', 'fg': '#00ff41', 'accent': '#00ff41', 'button_bg': '#005500'
        },
        'Gruvbox': {
            'bg': '#282828', 'panel': '#3c3836', 'fg': '#ebdbb2', 'accent': '#458588', 'button_bg': '#458588'
        },
        'Aura': {
            'bg': '#212436', 'panel': '#242a42', 'fg': '#ede9e6', 'accent': '#64ffda', 'button_bg': '#64ffda'
        },
        'Dracula': {
            'bg': '#282a36', 'panel': '#44475a', 'fg': '#f8f8f2', 'accent': '#bd93f9', 'button_bg': '#bd93f9'
        },
        'Nord': {
            'bg': '#2e3440', 'panel': '#3b4252', 'fg': '#d8dee9', 'accent': '#88c0d0', 'button_bg': '#88c0d0'
        },
        'Tomorrow Night Blue': {
            'bg': '#002451', 'panel': '#003366', 'fg': '#ffffff', 'accent': '#5c80e6', 'button_bg': '#5c80e6'
        },
        'Oceanic': {
            'bg': '#1b2b34', 'panel': '#2c3e50', 'fg': '#a7adba', 'accent': '#4ecdc4', 'button_bg': '#4ecdc4'
        },
        'Ubuntu': {
            'bg': '#310034', 'panel': '#431746', 'fg': '#f3f1f5', 'accent': '#e95420', 'button_bg': '#e95420'
        },
        'Windows 11': {
            'bg': '#1e1e1e', 'panel': '#2d2d2d', 'fg': '#ffffff', 'accent': '#0078d4', 'button_bg': '#0078d4'
        },
        'Atom': {
            'bg': '#282c34', 'panel': '#31333b', 'fg': '#abb2bf', 'accent': '#61afef', 'button_bg': '#61afef'
        },
        'One Dark': {
            'bg': '#282c34', 'panel': '#3d4048', 'fg': '#abb2bf', 'accent': '#c678dd', 'button_bg': '#c678dd'
        },
        'Material': {
            'bg': '#263238', 'panel': '#37474f', 'fg': '#eceff1', 'accent': '#42a5f5', 'button_bg': '#42a5f5'
        },
        'Ocean': {
            'bg': '#1b2b34', 'panel': '#2c3e50', 'fg': '#a7adba', 'accent': '#5fb2c8', 'button_bg': '#5fb2c8'
        },
        'Forest': {
            'bg': '#1c2120', 'panel': '#272d2c', 'fg': '#c0dfd7', 'accent': '#5e8d83', 'button_bg': '#5e8d83'
        },
        'Rose Pine': {
            'bg': '#191724', 'panel': '#26233a', 'fg': '#e0def4', 'accent': '#c4a7e7', 'button_bg': '#c4a7e7'
        },
    }
    
    def __init__(self, root):
        self.root = root
        self.current_theme = StringVar(value='Dark Blue')
    
    def apply_theme(self, theme_name):
        colors = self.themes.get(theme_name, self.themes['Dark Blue'])
        self.root.configure(bg=colors['bg'])
        
        
        app_instance = self.root.app
        app_instance.bg = colors['bg']
        app_instance.panel = colors['panel']
        app_instance.fg = colors['fg']
        app_instance.accent = colors['accent']
        app_instance.button_bg = colors['button_bg']
        
        
        for widget in self.root.winfo_children():
            self._update_widget_colors(widget, colors)
        
        
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TCombobox',
                        fieldbackground=colors['panel'],
                        background=colors['panel'],
                        foreground=colors['fg'],
                        selectbackground=colors['accent'],
                        selectforeground=colors['fg'],
                        bordercolor=colors['accent'])
        style.map('TCombobox',
                  fieldbackground=[('readonly', colors['panel'])],
                  background=[('readonly', colors['panel'])],
                  foreground=[('readonly', colors['fg'])])
        
        style.configure('TListbox',
                        fieldbackground=colors['panel'],
                        background=colors['panel'],
                        foreground=colors['fg'],
                        selectbackground=colors['accent'],
                        selectforeground=colors['fg'])
        
        style.configure('TScrollbar',
                        background=colors['panel'],
                        troughcolor=colors['bg'],
                        bordercolor=colors['accent'])
        
        self.current_theme.set(theme_name)

    def _update_widget_colors(self, widget, colors):
        try:
            widget.configure(bg=colors['bg'], fg=colors['fg'])
        except tk.TclError:
            pass
        
        try:
            if isinstance(widget, (tk.Entry, tk.Frame, tk.LabelFrame, tk.Listbox, scrolledtext.ScrolledText)):
                widget.configure(bg=colors['panel'], fg=colors['fg'])
            if isinstance(widget, tk.Entry):
                widget.configure(insertbackground=colors['fg'])
            if isinstance(widget, tk.Button):
                widget.configure(bg=colors['button_bg'], fg='white')
            if isinstance(widget, tk.Label) and widget.cget('text').startswith("Made By Huziad"):
                 widget.configure(bg=colors['bg'])
            if isinstance(widget, tk.Label) and widget.cget('text').startswith("Join our research group"):
                 widget.configure(bg=colors['bg'], fg=colors['accent'])
        except tk.TclError:
            pass
        
        for child in widget.winfo_children():
            self._update_widget_colors(child, colors)

# --- LinkLabel Class ---
class LinkLabel(tk.Label):
    def __init__(self, master, text, url, **kwargs):
        super().__init__(master, text=text, cursor="hand2", **kwargs)
        self.url = url
        self.bind("<Button-1>", self.open_link)
        # Store original color to use as hover color
        self.original_fg = self.cget("fg")
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def open_link(self, event):
        webbrowser.open_new(self.url)

    def on_enter(self, event):
        self.config(fg="#88c0d0") # Nord accent color for hover

    def on_leave(self, event):
        self.config(fg=self.original_fg)
# --- End LinkLabel Class ---

class PS3TextureReimporter:
    def __init__(self, root):
        self.root = root
        root.title('PS3 Texture Reimporter')
        root.geometry('1200x800')
        
        # Colors
        self.bg = '#161616'
        self.panel = '#1f1f1f'
        self.fg = '#e6e6e6'
        self.accent = '#3a7bd5'
        self.button_bg = '#3a7bd5'
        
        
        self.bin_file = StringVar()
        self.textures_folder = StringVar()
        
        
        self.width = StringVar(value="0")
        self.height = StringVar(value="0")
        
        self.offset = StringVar(value="0")
        self.selected_texture = StringVar()
        self.texture_count = StringVar(value="Textures: 0")
        self.texture_count_color = StringVar(value="red")
        
        self.format = StringVar(value='A8R8G8B8')
        self.swizzle = StringVar(value='Disabled')
        self.normalization = StringVar(value='NR')
        self.deswizzle = StringVar(value='Disabled')
        self.use_alpha = BooleanVar(value=True)
        self.srgb = BooleanVar(value=False)
        self.zoom_level = IntVar(value=100)
        self.is_zooming = False # New state for zoom mode
        
        
        self.root.app = self
        self.theme_manager = ThemeManager(root)
        
        
        self.textures = []
        self.current_image = None
        self.current_image_path = None
        self.reimported_image = None # To store the reimported preview
        self.preview_mode = 'selected' # 'selected' or 'reimported'
        
        self.build_ui()
        self.theme_manager.apply_theme('Dark Blue')
    
    def build_ui(self):
        
        menubar = Menu(self.root, bg=self.panel, fg=self.fg)
        self.root.config(menu=menubar)
        
        
        theme_menu = Menu(menubar, tearoff=0, bg=self.panel, fg=self.fg)
        menubar.add_cascade(label="Themes", menu=theme_menu)
        for theme_name in self.theme_manager.themes.keys():
            theme_menu.add_command(
                label=theme_name, 
                command=lambda name=theme_name: self.theme_manager.apply_theme(name)
            )
        
        
        main_frame = tk.Frame(self.root, bg=self.bg)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        
        left_panel = tk.Frame(main_frame, bg=self.bg, width=400)
        left_panel.pack(side='left', fill='y', padx=(0, 10))
        left_panel.pack_propagate(False)
        
        
        file_frame = tk.LabelFrame(left_panel, text="Binary File", bg=self.bg, fg=self.fg)
        file_frame.pack(fill='x', pady=(0, 10))
        
        tk.Entry(file_frame, textvariable=self.bin_file, bg=self.panel, fg=self.fg, 
                 insertbackground=self.fg, width=40).pack(side='left', fill='x', expand=True, padx=5, pady=5)
        tk.Button(file_frame, text="📂", command=self.browse_bin_file, bg=self.button_bg, 
                  fg='white', width=3).pack(side='right', padx=5, pady=5)
        
        
        folder_frame = tk.LabelFrame(left_panel, text="Textures Folder", bg=self.bg, fg=self.fg)
        folder_frame.pack(fill='x', pady=(0, 10))
        
        tk.Entry(folder_frame, textvariable=self.textures_folder, bg=self.panel, fg=self.fg, 
                 insertbackground=self.fg, width=40).pack(side='left', fill='x', expand=True, padx=5, pady=5)
        tk.Button(folder_frame, text="📁", command=self.browse_textures_folder, bg=self.button_bg, 
                  fg='white', width=3).pack(side='right', padx=5, pady=5)
        
        
        list_frame = tk.LabelFrame(left_panel, text="Textures (.dds/.png)", bg=self.bg, fg=self.fg)
        list_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        
        count_label = tk.Label(list_frame, textvariable=self.texture_count, bg=self.bg, 
                               fg=self.texture_count_color.get(), font=('Arial', 10, 'bold'))
        count_label.pack(anchor='w', padx=5, pady=5)
        self.texture_count_label = count_label # Store reference for theme update
        
        
        listbox_frame = tk.Frame(list_frame, bg=self.bg)
        listbox_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.texture_listbox = tk.Listbox(listbox_frame, bg=self.panel, fg=self.fg, 
                                          selectbackground=self.accent, selectforeground='white')
        scrollbar = ttk.Scrollbar(listbox_frame, orient='vertical', command=self.texture_listbox.yview)
        self.texture_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.texture_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        self.texture_listbox.bind('<<ListboxSelect>>', self.on_texture_select)
        
        
        tk.Button(list_frame, text="🔄 Refresh List", command=self.refresh_texture_list, 
                  bg=self.button_bg, fg='white').pack(pady=5)
        
        
        options_frame = tk.LabelFrame(left_panel, text="Reimport Options", bg=self.bg, fg=self.fg)
        options_frame.pack(fill='x', pady=(0, 10))
        
        
        
        tk.Label(options_frame, text="Width:", bg=self.bg, fg=self.fg).grid(row=0, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(options_frame, textvariable=self.width, bg=self.panel, fg=self.fg, 
                 insertbackground=self.fg, width=15).grid(row=0, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Label(options_frame, text="Height:", bg=self.bg, fg=self.fg).grid(row=1, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(options_frame, textvariable=self.height, bg=self.panel, fg=self.fg, 
                 insertbackground=self.fg, width=15).grid(row=1, column=1, sticky='w', padx=5, pady=2)
        # ----------------------------------------
        
        
        tk.Label(options_frame, text="Offset:", bg=self.bg, fg=self.fg).grid(row=2, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(options_frame, textvariable=self.offset, bg=self.panel, fg=self.fg, 
                 insertbackground=self.fg, width=15).grid(row=2, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Label(options_frame, text="Format:", bg=self.bg, fg=self.fg).grid(row=3, column=0, sticky='w', padx=5, pady=2)
        formats = sorted(list(FORMAT_MAPPING.keys()))
        ttk.Combobox(options_frame, textvariable=self.format, values=formats, 
                     state='readonly', width=13).grid(row=3, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Label(options_frame, text="Swizzle Blocks:", bg=self.bg, fg=self.fg).grid(row=4, column=0, sticky='w', padx=5, pady=2)
        sw_modes = ['Disabled', 'NORMAL', 'SZ', 'LN', 'NR', 'UN']
        self.swizzle.set('Disabled') # Set default to English
        ttk.Combobox(options_frame, textvariable=self.swizzle, values=sw_modes, 
                     state='readonly', width=13).grid(row=4, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Label(options_frame, text="Normalization:", bg=self.bg, fg=self.fg).grid(row=5, column=0, sticky='w', padx=5, pady=2)
        norm_modes = ['NR', 'UN']
        ttk.Combobox(options_frame, textvariable=self.normalization, values=norm_modes, 
                     state='readonly', width=13).grid(row=5, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Label(options_frame, text="Deswizzle Pixels:", bg=self.bg, fg=self.fg).grid(row=6, column=0, sticky='w', padx=5, pady=2)
        self.deswizzle.set('Disabled') # Set default to English
        ttk.Combobox(options_frame, textvariable=self.deswizzle, values=sw_modes, 
                     state='readonly', width=13).grid(row=6, column=1, sticky='w', padx=5, pady=2)
        
        
        tk.Checkbutton(options_frame, text="Use Alpha", variable=self.use_alpha, 
                        bg=self.bg, fg=self.fg, selectcolor=self.panel).grid(row=7, column=0, columnspan=2, sticky='w', padx=5, pady=2)
        tk.Checkbutton(options_frame, text="Apply sRGB", variable=self.srgb, 
                        bg=self.bg, fg=self.fg, selectcolor=self.panel).grid(row=8, column=0, columnspan=2, sticky='w', padx=5, pady=2)
        
        
        # New frame for zoom controls and button
        control_frame = tk.Frame(options_frame, bg=self.bg)
        control_frame.grid(row=9, column=0, columnspan=2, sticky='ew', padx=5, pady=5)
        
        zoom_frame = tk.Frame(control_frame, bg=self.bg)
        zoom_frame.pack(side='left')
        
        tk.Label(zoom_frame, text="Zoom:", bg=self.bg, fg=self.fg).pack(side='left')
        tk.Button(zoom_frame, text="➖", command=lambda: self.adjust_zoom(-10), 
                  bg=self.button_bg, fg='white', width=3).pack(side='left', padx=5)
        tk.Button(zoom_frame, text="➕", command=lambda: self.adjust_zoom(10), 
                  bg=self.button_bg, fg='white', width=3).pack(side='left')
        self.zoom_label_var = tk.StringVar(value=f"{self.zoom_level.get()}%")
        tk.Label(zoom_frame, textvariable=self.zoom_label_var, bg=self.bg, fg=self.fg).pack(side='left', padx=(5,0))
        
        # New Magnifier Button
        self.magnifier_button = tk.Button(control_frame, text="Magnifier", command=self.toggle_magnifier,
                                          bg='#FF5722', fg='white', width=10)
        self.magnifier_button.pack(side='right')
        
        
        tk.Button(options_frame, text="REIMPORT SELECTED", command=self.reimport_texture, 
                  bg='#4CAF50', fg='white', font=('Arial', 10, 'bold')).grid(row=10, column=0, columnspan=2, pady=10)
        
        
        # Right panel
        right_panel = tk.Frame(main_frame, bg=self.bg)
        right_panel.pack(side='right', fill='both', expand=True)
        
        
        preview_frame = tk.LabelFrame(right_panel, text="Texture Preview", bg=self.bg, fg=self.fg)
        preview_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        self.preview_label = tk.Label(preview_frame, bg=self.panel, text="Select a texture to preview")
        self.preview_label.pack(fill='both', expand=True, padx=5, pady=5)
        
        # New button for reimported preview
        tk.Button(preview_frame, text="View Reimported Texture", command=self.view_reimported_texture,
                  bg=self.accent, fg='white', font=('Arial', 9)).pack(pady=5)
        
        
        log_frame = tk.LabelFrame(right_panel, text="Log", bg=self.bg, fg=self.fg)
        log_frame.pack(fill='x', expand=False)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, bg=self.panel, fg=self.fg, 
                                                 insertbackground=self.fg, wrap=tk.WORD, height=10)
        self.log_text.pack(fill='both', expand=True, padx=5, pady=5)
        self.log_text.config(state=tk.DISABLED)
        
        
        # Credit label
        credit_frame = tk.Frame(self.root, bg=self.bg)
        credit_frame.pack(side='bottom', fill='x', pady=5)
        
        credit_label = tk.Label(credit_frame, text="Made By Huziad", bg=self.bg, fg=self.fg, 
                                font=('Arial', 10, 'bold'))
        credit_label.pack(side='left', padx=10)
        
        # Link Label
        link_text = "Join our research group and help me grow by joining!"
        discord_url = "https://discord.gg/muctMgr4Dv"
        
        LinkLabel(
            credit_frame, 
            text=link_text, 
            url=discord_url, 
            bg=self.bg, 
            fg=self.accent, 
            font=('Arial', 10, 'underline')
        ).pack(side='right', padx=10)


    # --- Magnifier/Zoom Methods ---
    def toggle_magnifier(self):
        self.is_zooming = not self.is_zooming
        if self.is_zooming:
            self.magnifier_button.config(text="Magnifier (ON)", bg='#4CAF50')
            self.preview_label.bind("<Button-1>", self.on_left_click_zoom_in)
            self.preview_label.bind("<Button-3>", self.on_right_click_zoom_out)
            self.log_message("Magnifier ON. Left-click to zoom in, Right-click to zoom out.")
        else:
            self.magnifier_button.config(text="Magnifier", bg='#FF5722')
            self.preview_label.unbind("<Button-1>")
            self.preview_label.unbind("<Button-3>")
            self.log_message("Magnifier OFF.")

    def on_left_click_zoom_in(self, event):
        self.adjust_zoom(25)
        self.log_message(f"Zoom In: {self.zoom_level.get()}%")

    def on_right_click_zoom_out(self, event):
        self.adjust_zoom(-25)
        self.log_message(f"Zoom Out: {self.zoom_level.get()}%")
    # -----------------------------
    
    def browse_bin_file(self):
        filename = filedialog.askopenfilename(
            title="Select Binary File",
            filetypes=[("Binary files", "*.bin"), ("All files", "*.*")]
        )
        if filename:
            self.bin_file.set(filename)
            self.log_message(f"Binary file selected: {filename}")
    
    def browse_textures_folder(self):
        folder = filedialog.askdirectory(title="Select Textures Folder")
        if folder:
            self.textures_folder.set(folder)
            self.scan_textures_folder()
            self.log_message(f"Textures folder selected: {folder}")
    
    def scan_textures_folder(self):
        folder = self.textures_folder.get()
        if not folder or not os.path.exists(folder):
            return
        
        self.textures = [f for f in os.listdir(folder) if f.lower().endswith('.dds') or f.lower().endswith('.png')] # Added .png for wider compatibility
        
        self.texture_listbox.delete(0, tk.END)
        for texture in self.textures:
            self.texture_listbox.insert(tk.END, texture)
        
        count = len(self.textures)
        self.texture_count.set(f"Textures: {count}")
        
        if count > 0:
            self.texture_count_color.set("green")
            
            self.texture_count_label.config(fg="green")
            self.log_message(f"Found {count} texture files (.dds/.png)")
        else:
            self.texture_count_color.set("red")
            
            self.texture_count_label.config(fg="red")
            self.log_message("No texture files (.dds/.png) found in the folder")
    
    def refresh_texture_list(self):
        self.scan_textures_folder()
        self.log_message("Texture list refreshed")
    
    def on_texture_select(self, event):
        selection = self.texture_listbox.curselection()
        if not selection:
            return
        
        texture_name = self.texture_listbox.get(selection[0])
        folder = self.textures_folder.get()
        texture_path = os.path.join(folder, texture_name)
        
        try:
            img = Image.open(texture_path)
            self.current_image = img
            self.current_image_path = texture_path
            self.preview_mode = 'selected' # Reset to selected image preview
            self.update_preview()
            self.log_message(f"Selected texture: {texture_name} (W:{img.width}, H:{img.height})")
            
            
            self.width.set(str(img.width))
            self.height.set(str(img.height))
            # ---------------------------------------------------------
            
        except Exception as e:
            self.log_message(f"Error loading texture: {str(e)}")

    def adjust_zoom(self, amount):
        new_zoom = self.zoom_level.get() + amount
        # Increased maximum zoom for better magnifying effect
        if 10 <= new_zoom <= 400: 
            self.zoom_level.set(new_zoom)
            self.zoom_label_var.set(f"{new_zoom}%")
            self.update_preview()
            # No need for the original manual update of the zoom label, using StringVar now
            
    def update_preview(self):
        
        # Determine which image to preview
        if self.preview_mode == 'reimported' and self.reimported_image:
            img_to_preview = self.reimported_image
            preview_source = "Reimported"
        elif self.current_image:
            img_to_preview = self.current_image
            preview_source = "Selected"
        else:
            self.preview_label.configure(image="", text="Select a texture to preview")
            return
            
        zoom = self.zoom_level.get() / 100.0
        
        try:
            # Always use the actual size of the image being displayed for scaling
            img_w = img_to_preview.width
            img_h = img_to_preview.height

            
            preview_width = int(img_w * zoom)
            preview_height = int(img_h * zoom)
            
            # Use original size for the label if zoom is 100%
            info_text = f"{preview_source} Texture ({img_w}x{img_h})"

            
            if preview_width <= 0 or preview_height <= 0:
                 self.preview_label.configure(image="", text="Image too small or zoom too low")
                 return
            
            img_resized = img_to_preview.resize((preview_width, preview_height), Image.NEAREST if zoom > 1.0 else Image.LANCZOS)
            img_tk = ImageTk.PhotoImage(img_resized)
            
            self.preview_label.configure(image=img_tk, text=info_text, compound='top')
            self.preview_label.image = img_tk
        
        except Exception as e:
            self.log_message(f"Error updating preview: {str(e)}")

    def view_reimported_texture(self):
        if self.reimported_image is None:
            self.log_message("WARNING: No reimported texture data available yet.")
            return

        self.preview_mode = 'reimported'
        self.update_preview()
        self.log_message("Displaying reimported texture preview.")
        
    
    def log_message(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def reimport_texture(self):
        if not self.bin_file.get():
            self.log_message("ERROR: No binary file selected")
            return
        
        if not self.current_image_path:
            self.log_message("ERROR: No texture selected")
            return
        
        try:
            # Interpret offset as hex or decimal
            offset = int(self.offset.get(), 0) 
        except ValueError:
            self.log_message("ERROR: Offset must be a valid number (decimal or hexadecimal)")
            return
        
        try:
            
            width = int(self.width.get())
            height = int(self.height.get())
            if width <= 0 or height <= 0:
                raise ValueError("Width and Height must be greater than 0.")
        except ValueError as e:
            self.log_message(f"ERROR: Invalid Width/Height. {e}")
            return
        
        
        thread = threading.Thread(target=self._reimport_thread, args=(offset, width, height)) 
        thread.daemon = True
        thread.start()
    
    # --- MODIFIED: DXT and Linear logic separated ---
    def _reimport_thread(self, offset, width, height): 
        self.log_message(f"Starting reimport at offset: {hex(offset)} (W:{width}, H:{height})")
        
        try:
            texture_path = self.current_image_path
            fmt = self.format.get()
            encoded_data = None
            img = None
            
            if fmt.startswith('DXT'):
                # --- CASE 1: DXT Formats (Read compressed binary file) ---
                self.log_message(f"DXT Mode: Reading compressed DXT data directly from {os.path.basename(texture_path)}.")
                
                if not texture_path.lower().endswith('.dds'):
                     self.log_message(f"❌ DXT ERROR: Format {fmt} requires a .DDS file for binary reimport.")
                     return

                with open(texture_path, 'rb') as f:
                    # Skip the DDS header (128 bytes)
                    f.seek(128) 
                    encoded_data = f.read()

                # For the preview, open the DDS using PIL. We use the Image object for size/preview, NOT for data encoding.
                img = Image.open(texture_path)
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')

                # Apply Swizzle Blocks DXT *after* reading the binary data
                swizzle_mode = self.swizzle.get()
                if swizzle_mode != 'Disabled':
                    self.log_message(f"Applying Swizzle Blocks mode: {swizzle_mode}")
                    encoded_data = reorder_dxt_blocks_variant(
                        encoded_data, width, height, fmt, swizzle_mode
                    )
            
            else:
                # --- CASE 2: Linear Formats (Encoding with PIL) ---
                
                img = Image.open(texture_path)
                
                
                if img.width != width or img.height != height:
                    self.log_message(f"WARNING: Resizing image from {img.width}x{img.height} to {width}x{height}")
                    
                    img = img.resize((width, height), Image.LANCZOS)
                    
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')
                
                
                # Apply Deswizzle Pixels before encoding
                if self.deswizzle.get() != 'Disabled':
                    
                    self.log_message(f"Applying Deswizzle Pixels mode: {self.deswizzle.get()}")
                    img = swizzle_pixels_morton(img, self.deswizzle.get())
                
                
                pixels = list(img.getdata())
                
                
                self.log_message(f"Encoding to format: {fmt} (Use Alpha: {self.use_alpha.get()})")
                encoded_data = encode_linear(pixels, fmt, self.use_alpha.get())
            
            
            # --- Data check (prevents 'NoneType has no len()' error) ---
            if encoded_data is None:
                self.log_message(f"❌ ERROR: Encoding for format {fmt} returned empty data. Check encode_linear implementation.")
                return

            file_size = os.path.getsize(self.bin_file.get())
            data_len = len(encoded_data)
            
            if offset + data_len > file_size:
                self.log_message(f"❌ ERROR: Data size ({data_len} bytes) exceeds binary file size ({file_size} bytes) at offset {hex(offset)}")
                
                # Diagnostic help for failed DXT or Linear size mismatch
                expected_size = width * height * 4
                if fmt in ('R5G6B5', 'R6G5B5', 'R5G5B5A1', 'A1R5G5B5', 'G8B8'):
                    expected_size = width * height * 2 # 16-bit formats
                elif fmt in ('B8', 'HILO8', 'HILO_S8'):
                     expected_size = width * height * 1 # 8-bit formats
                
                # Check for DXT mismatch specifically
                if fmt.startswith('DXT'):
                    dxt_expected = ((width + 3) // 4) * ((height + 3) // 4) * (16 if fmt in ('DXT2', 'DXT3', 'DXT4', 'DXT5') else 8)
                    if data_len > dxt_expected:
                        self.log_message(f"   Suggestion: DXT size mismatch. Expected {dxt_expected} bytes, got {data_len} bytes. Confirm .dds was created with DXT compression or header was skipped.")
                
                # Check for Linear mismatch specifically
                elif data_len > expected_size:
                    self.log_message(f"   Suggestion: Linear size mismatch. Expected {expected_size} bytes (approx) for format {fmt}, got {data_len} bytes. Check Width/Height values.")
                
                return
            
            # Store the reimported image for preview before writing to file
            self.reimported_image = img.copy()
            self.reimported_image.info['reimport_info'] = f"Format: {fmt}, Swizzle: {self.swizzle.get()}, Alpha: {self.use_alpha.get()}"
            
            
            with open(self.bin_file.get(), 'r+b') as f:
                f.seek(offset)
                f.write(encoded_data)
            
            self.log_message(f"✅ Texture reimported successfully at {hex(offset)}")
            self.preview_mode = 'reimported'
            self.root.after(0, self.update_preview) # Update preview in the main thread
            
        except Exception as e:
            self.log_message(f"❌ Error during reimport: {str(e)}")
    # --- END MODIFICATION ---

if __name__ == "__main__":
    root = tk.Tk()
    app = PS3TextureReimporter(root)
    root.mainloop()
