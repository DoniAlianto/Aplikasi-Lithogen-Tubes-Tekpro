import sqlite3
from pathlib import Path
from datetime import datetime

import streamlit as st

DB_PATH = Path(__file__).with_name("lithogen.db")

st.set_page_config(
    page_title="LithoGen | Visualisasi Litologi",
    page_icon="🪨",
    layout="wide",
)

# ------------------------- DATABASE -------------------------
ROCK_SEED = [
    ("Batupasir", "Sandstone", "#F2D16B", "Pasir (0,0625–2 mm)",
     "Kuarsa, feldspar, fragmen batuan", "Sungai, pantai, delta, gurun",
     "sand", "Butiran pasir yang relatif seragam."),
    ("Batulempung", "Claystone", "#A66B45", "Lempung (<0,0039 mm)",
     "Mineral lempung", "Danau, dataran banjir, laut tenang",
     "clay", "Material sangat halus yang mengalami litifikasi."),
    ("Serpih", "Shale", "#777777", "Lempung hingga lanau",
     "Mineral lempung, kuarsa halus, bahan organik", "Laut tenang, danau",
     "shale", "Memiliki kecenderungan membelah sejajar bidang perlapisan."),
    ("Batulanau", "Siltstone", "#B5A58A", "Lanau (0,0039–0,0625 mm)",
     "Kuarsa halus, feldspar, mineral lempung", "Dataran banjir, delta, laut",
     "silt", "Ukuran butir berada di antara lempung dan pasir."),
    ("Konglomerat", "Conglomerate", "#C99A65", "Kerikil (>2 mm)",
     "Fragmen membundar, matriks, semen", "Sungai berenergi tinggi, kipas aluvial",
     "conglomerate", "Mengandung fragmen berukuran kerikil yang membundar."),
    ("Breksi Sedimen", "Sedimentary Breccia", "#B87952", "Kerikil (>2 mm)",
     "Fragmen menyudut, matriks, semen", "Kipas aluvial, talus, aliran rombakan",
     "breccia", "Mengandung fragmen kasar yang umumnya menyudut."),
    ("Batugamping", "Limestone", "#D9D0B5", "Bervariasi",
     "Kalsit dan/atau aragonit", "Laut dangkal, terumbu, platform karbonat",
     "limestone", "Batuan karbonat yang umumnya didominasi mineral kalsit."),
    ("Batubara", "Coal", "#292929", "Tidak ditentukan seperti klastik",
     "Material organik kaya karbon", "Rawa dan lingkungan akumulasi tumbuhan",
     "coal", "Terbentuk dari akumulasi material tumbuhan yang terawetkan."),
    ("Garam Batu", "Rock Salt", "#E8E3D8", "Kristalin",
     "Halit", "Cekungan evaporit", "evaporite", "Batuan evaporit yang didominasi halit."),
    ("Gipsum", "Gypsum Rock", "#E5DCC8", "Kristalin",
     "Gipsum", "Cekungan evaporit", "gypsum", "Batuan evaporit yang didominasi mineral gipsum."),
]

PATTERNS = {
    "sand": "repeating-linear-gradient(25deg, transparent 0 5px, #8b6d35 5px 6px, transparent 6px 11px)",
    "clay": "repeating-linear-gradient(0deg, #a66b45 0 2px, #d6a17c 2px 4px)",
    "shale": "repeating-linear-gradient(0deg, #555 0 2px, #aaa 2px 3px, #666 3px 6px)",
    "silt": "radial-gradient(#766b5b 1px, transparent 1.5px)",
    "conglomerate": "radial-gradient(circle, #6d5842 2px, transparent 2.5px)",
    "breccia": "repeating-linear-gradient(45deg, #7b4d37 0 3px, #c99a7b 3px 7px)",
    "limestone": "radial-gradient(circle, #8c897e 1px, transparent 1.5px)",
    "coal": "repeating-linear-gradient(135deg, #111 0 4px, #555 4px 5px)",
    "evaporite": "repeating-linear-gradient(45deg, #aaa 0 1px, transparent 1px 8px)",
    "gypsum": "repeating-linear-gradient(-45deg, #b6aa91 0 1px, transparent 1px 7px)",
}
STRUCTURES = {
    "Masif (Massive)": "massive",
    "Perlapisan (Bedding)": "bedding",
    "Silang Siur (Cross-bedding)": "cross",
    "Perlapisan Bersusun (Graded)": "graded",
}

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                english_name TEXT,
                color TEXT,
                grain_size TEXT,
                composition TEXT,
                environment TEXT,
                pattern TEXT,
                description TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS layers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rock_id INTEGER NOT NULL,
                rock_name TEXT NOT NULL,
                thickness REAL NOT NULL,
                structure TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (rock_id) REFERENCES rocks(id)
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM rocks").fetchone()[0]
        if count == 0:
            conn.executemany("""
                INSERT INTO rocks
                (name, english_name, color, grain_size, composition, environment, pattern, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ROCK_SEED)

def get_rocks():
    with connect() as conn:
        return conn.execute("SELECT * FROM rocks ORDER BY name").fetchall()

def get_layers():
    with connect() as conn:
        # ID terkecil dianggap lapisan yang lebih dahulu ditambahkan (lebih tua).
        return conn.execute("SELECT * FROM layers ORDER BY id ASC").fetchall()

def add_layer(rock, thickness, structure):
    with connect() as conn:
        conn.execute("""
            INSERT INTO layers (rock_id, rock_name, thickness, structure, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (rock["id"], rock["name"], thickness, structure, datetime.now().isoformat(timespec="seconds")))

def clear_layers():
    with connect() as conn:
        conn.execute("DELETE FROM layers")

def add_rock(name, english, color, grain, composition, environment, description):
    with connect() as conn:
        conn.execute("""
            INSERT INTO rocks
            (name, english_name, color, grain_size, composition, environment, pattern, description)
            VALUES (?, ?, ?, ?, ?, ?, 'sand', ?)
        """, (name, english, color, grain, composition, environment, description))

init_db()
rocks = get_rocks()
rock_by_name = {r["name"]: r for r in rocks}

# ------------------------- THEME + STYLE -------------------------
st.sidebar.markdown("## ⚙️ Pengaturan Tampilan")
theme_choice = st.sidebar.radio(
    "Pilih tema aplikasi", ["Terang", "Gelap"], horizontal=True,
    key="lithogen_theme", help="Tema dapat diubah kapan saja dari panel ini."
)

if theme_choice == "Gelap":
    palette = {"page":"#101923", "surface":"#182633", "surface2":"#203342", "text":"#E8F0F5", "muted":"#A8BBC8", "border":"#344B5B", "hero1":"#123C3A", "hero2":"#245B70", "shadow":"rgba(0,0,0,.24)", "strat_bg":"#263744", "layer_text":"#101820"}
else:
    palette = {"page":"#F3F7F8", "surface":"#FFFFFF", "surface2":"#EAF2F3", "text":"#20313B", "muted":"#637783", "border":"#D6E2E5", "hero1":"#145B50", "hero2":"#367D91", "shadow":"rgba(31,61,71,.08)", "strat_bg":"#EDF3F4", "layer_text":"#17252C"}

st.markdown(f"""
<style>
:root {{ color-scheme: {'dark' if theme_choice == 'Gelap' else 'light'}; }}
.stApp {{ background:{palette['page']}; color:{palette['text']}; }}
[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{padding-top:1.6rem; padding-bottom:2rem; max-width:1400px;}}
[data-testid="stSidebar"] {{background:{palette['surface2']}; border-right:1px solid {palette['border']};}}
.hero {{background:linear-gradient(118deg,{palette['hero1']},{palette['hero2']}); color:#fff; padding:1.65rem 1.8rem; border-radius:20px; margin-bottom:1.35rem; box-shadow:0 12px 28px {palette['shadow']}; border:1px solid rgba(255,255,255,.12);}}
.hero h1 {{margin:0; font-size:2.25rem; letter-spacing:-.04em; color:#fff;}}
.hero p {{margin:.4rem 0 0; color:#EAF8F5; opacity:.95;}}
.litho-preview {{width:100%; height:170px; border:1px solid {palette['border']}; border-radius:12px; background-size:18px 18px; margin:.6rem 0 1rem; box-shadow:inset 0 0 0 1px rgba(255,255,255,.12);}}
.strat-wrap {{display:flex; justify-content:center; align-items:flex-end; min-height:300px; padding:20px; background:{palette['strat_bg']}; border:1px solid {palette['border']}; border-radius:14px;}}
.strat-column {{width:min(300px,90%); display:flex; flex-direction:column-reverse; border:2px solid {palette['border']}; background:{palette['surface']}; border-radius:5px; overflow:hidden;}}
.strat-layer {{display:flex; align-items:center; justify-content:center; color:{palette['layer_text']}; font-size:12px; font-weight:700; text-align:center; border-top:1px solid rgba(40,50,55,.45); padding:3px; overflow:hidden; box-sizing:border-box;}}
.small-muted {{color:{palette['muted']}; font-size:.85rem;}}
.stButton > button {{border-radius:10px; font-weight:600;}}
[data-testid="stForm"] {{border:1px solid {palette['border']}; border-radius:14px; padding:1rem; background:{palette['surface']};}}
[data-testid="stExpander"] {{border:1px solid {palette['border']}; border-radius:12px;}}
[data-testid="stMetric"] {{background:{palette['surface']}; border:1px solid {palette['border']}; padding:12px; border-radius:12px;}}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🪨 LithoGen</h1>
  <p>Visualisasi Litologi Batuan Sedimen · Standar warna dan pola litologi</p>
</div>
""", unsafe_allow_html=True)

# ------------------------- MAIN LAYOUT -------------------------
input_col, preview_col = st.columns([1, 1.25], gap="large")

with input_col:
    st.subheader("🧭 1. Input Data Batuan")
    selected_name = st.selectbox("Pilihan cepat batuan", list(rock_by_name.keys()))
    with st.form("rock_form"):
        rock_name = st.selectbox(
            "Nama Batuan Sedimen",
            list(rock_by_name.keys()),
            index=list(rock_by_name.keys()).index(selected_name),
            help="Pilih jenis batuan yang ingin divisualisasikan."
        )
        thickness = st.number_input("Ketebalan Lapisan (m)", min_value=0.5, max_value=50.0, value=2.5, step=0.5)
        structure_label = st.selectbox("Struktur Sedimen", list(STRUCTURES.keys()))
        submitted = st.form_submit_button("Tampilkan Litologi", type="primary", use_container_width=True)
    if submitted:
        st.session_state["active_rock"] = rock_name

    with st.expander("＋ Tambahkan jenis batuan ke database"):
        with st.form("new_rock_form"):
            new_name = st.text_input("Nama batuan")
            new_english = st.text_input("Nama bahasa Inggris")
            new_color = st.color_picker("Warna litologi", "#D9C28F")
            new_grain = st.text_input("Ukuran butir", "Bervariasi")
            new_comp = st.text_input("Komposisi utama")
            new_env = st.text_input("Lingkungan pengendapan")
            new_desc = st.text_area("Deskripsi singkat")
            add_new = st.form_submit_button("Simpan jenis batuan")
        if add_new:
            if not new_name.strip():
                st.error("Nama batuan wajib diisi.")
            else:
                try:
                    add_rock(new_name.strip(), new_english.strip(), new_color, new_grain.strip(),
                             new_comp.strip(), new_env.strip(), new_desc.strip())
                    st.success("Jenis batuan berhasil disimpan ke SQLite. Muat ulang halaman untuk memperbarui pilihan.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Nama batuan tersebut sudah ada di database.")

with preview_col:
    st.subheader("🎨 2. Hasil Visualisasi Litologi")
    active_name = st.session_state.get("active_rock", rocks[0]["name"])
    active = rock_by_name.get(active_name, rocks[0])
    pattern = PATTERNS.get(active["pattern"], PATTERNS["sand"])
    st.markdown(
        f'<div class="litho-preview" style="background-color:{active["color"]};background-image:{pattern};"></div>',
        unsafe_allow_html=True
    )
    st.markdown(f"### {active['name']}")
    st.caption(active["english_name"] or "Nama bahasa Inggris belum tersedia")
    st.markdown(f"**Deskripsi:** {active['description'] or '-'}")
    detail1, detail2 = st.columns(2)
    with detail1:
        st.markdown(f"**Kode warna**  \n`{active['color']}`")
        st.markdown(f"**Ukuran butir (Wentworth)**  \n{active['grain_size']}")
    with detail2:
        st.markdown(f"**Komposisi utama**  \n{active['composition']}")
        st.markdown(f"**Lingkungan pengendapan**  \n{active['environment']}")
    if st.button("+ Tambahkan ke Kolom Stratigrafi", type="secondary", use_container_width=True):
        add_layer(active, thickness, STRUCTURES[structure_label])
        st.success(f"{active['name']} ditambahkan ke kolom stratigrafi.")

st.divider()

# ------------------------- STRATIGRAPHIC COLUMN -------------------------
left, right = st.columns([1.2, 1], gap="large")
with left:
    st.subheader("🪨 3. Kolom Stratigrafi")
    st.caption("Urutan lapisan ditampilkan dari bawah (lebih tua) ke atas (lebih muda), sesuai prinsip superposisi.")
with right:
    if st.button("Reset Kolom Stratigrafi", type="secondary", use_container_width=True):
        clear_layers()
        st.rerun()

layers = get_layers()
if not layers:
    st.info("Belum ada lapisan ditambahkan. Pilih batuan, lalu tekan tombol “Tambahkan ke Kolom Stratigrafi”.")
else:
    total_thickness = sum(float(layer["thickness"]) for layer in layers)
    layer_html = []
    for layer in layers:
        rock = rock_by_name.get(layer["rock_name"])
        if rock is None:
            continue
        pat = PATTERNS.get(rock["pattern"], PATTERNS["sand"])
        # Skala visual dibatasi agar kolom tetap muat pada halaman.
        height_px = max(34, min(120, float(layer["thickness"]) / max(total_thickness, 1) * 360))
        layer_html.append(
            f'<div class="strat-layer" title="{layer["rock_name"]} · {layer["thickness"]} m" '
            f'style="height:{height_px:.0f}px;background-color:{rock["color"]};'
            f'background-image:{pat};">{layer["rock_name"]}<br>{layer["thickness"]:g} m</div>'
        )
    st.markdown('<div class="strat-wrap"><div class="strat-column">' + "".join(layer_html) + '</div></div>',
                unsafe_allow_html=True)
    st.markdown(f"**Jumlah lapisan:** {len(layers)} &nbsp; · &nbsp; **Total ketebalan:** {total_thickness:g} m")
    with st.expander("Lihat detail lapisan tersimpan"):
        for index, layer in enumerate(layers, start=1):
            st.write(f"{index}. {layer['rock_name']} — {layer['thickness']:g} m — {layer['structure']}")

st.divider()
st.markdown('<p class="small-muted">LithoGen · Data disimpan secara lokal pada file <code>lithogen.db</code>.</p>',
            unsafe_allow_html=True)
