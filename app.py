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

# ------------------------- DATABASE & WENTWORTH (1922) -------------------------
WENTWORTH_SCALE = [
    "Bongkah / Boulder (>256 mm)",
    "Berangkal / Cobble (64–256 mm)",
    "Kerakal / Pebble (4–64 mm)",
    "Kerikil / Granule (2–4 mm)",
    "Pasir Sangat Kasar / Very Coarse Sand (1–2 mm)",
    "Pasir Kasar / Coarse Sand (0,5–1 mm)",
    "Pasir Sedang / Medium Sand (0,25–0,5 mm)",
    "Pasir Halus / Fine Sand (0,125–0,25 mm)",
    "Pasir Sangat Halus / Very Fine Sand (0,0625–0,125 mm)",
    "Lanau / Silt (0,0039–0,0625 mm)",
    "Lempung / Clay (<0,0039 mm)",
    "Bervariasi / Karbonat / Kristalin / Non-klastik",
]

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

def default_wentworth_index(grain_text: str) -> int:
    """Mencocokkan deskripsi ukuran butir awal dengan index WENTWORTH_SCALE."""
    g = (grain_text or "").lower()
    if "bongkah" in g or "boulder" in g:
        return 0
    if "berangkal" in g or "cobble" in g:
        return 1
    if "kerakal" in g or "pebble" in g:
        return 2
    if "kerikil" in g or "granule" in g or ">2" in g:
        return 3
    if "pasir" in g or "sand" in g:
        return 6  # Default: Pasir Sedang / Medium Sand
    if "lanau" in g or "silt" in g:
        return 9
    if "lempung" in g or "clay" in g:
        return 10
    return 11  # Bervariasi / Non-klastik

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
                grain_size TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (rock_id) REFERENCES rocks(id)
            )
        """)
        # Migrasi otomatis jika tabel layers lama belum memiliki kolom grain_size
        layer_cols = [row["name"] for row in conn.execute("PRAGMA table_info(layers)").fetchall()]
        if "grain_size" not in layer_cols:
            conn.execute("ALTER TABLE layers ADD COLUMN grain_size TEXT")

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

def add_layer(rock, thickness, structure, grain_size):
    with connect() as conn:
        conn.execute("""
            INSERT INTO layers (rock_id, rock_name, thickness, structure, grain_size, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (rock["id"], rock["name"], thickness, structure, grain_size, datetime.now().isoformat(timespec="seconds")))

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

# ------------------------- STYLE (ADAPTIF TEMA STREAMLIT) -------------------------
st.markdown("""
<style>
.block-container {padding-top:1.6rem; padding-bottom:2rem; max-width:1400px;}
.hero {background:linear-gradient(118deg,#145B50,#367D91); color:#fff; padding:1.65rem 1.8rem; border-radius:20px; margin-bottom:1.35rem; box-shadow:0 12px 28px rgba(0,0,0,.15); border:1px solid rgba(255,255,255,.12);}
.hero h1 {margin:0; font-size:2.25rem; letter-spacing:-.04em; color:#fff;}
.hero p {margin:.4rem 0 0; color:#EAF8F5; opacity:.95;}
.litho-preview {width:100%; height:170px; border:1px solid rgba(128,128,128,.35); border-radius:12px; background-size:18px 18px; margin:.6rem 0 1rem; box-shadow:inset 0 0 0 1px rgba(255,255,255,.12);}
.strat-wrap {display:flex; justify-content:center; align-items:flex-end; min-height:300px; padding:20px; background:var(--secondary-background-color); border:1px solid rgba(128,128,128,.3); border-radius:14px;}
.strat-column {width:min(300px,90%); display:flex; flex-direction:column-reverse; border:2px solid rgba(128,128,128,.45); background:var(--background-color); border-radius:5px; overflow:hidden;}
.strat-layer {display:flex; align-items:center; justify-content:center; color:#17252C; text-shadow:0 0 3px rgba(255,255,255,.8); font-size:12px; font-weight:700; text-align:center; border-top:1px solid rgba(40,50,55,.45); padding:3px; overflow:hidden; box-sizing:border-box;}
.small-muted {opacity:0.7; font-size:.85rem;}
.stButton > button {border-radius:10px; font-weight:600;}
[data-testid="stForm"] {border:1px solid rgba(128,128,128,.3); border-radius:14px; padding:1rem; background:var(--secondary-background-color);}
[data-testid="stExpander"] {border:1px solid rgba(128,128,128,.3); border-radius:12px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🪨 LithoGen</h1>
  <p>Visualisasi Litologi Batuan Sedimen · Standar warna, pola litologi &amp; Skala Wentworth (1922)</p>
</div>
""", unsafe_allow_html=True)

# ------------------------- MAIN LAYOUT -------------------------
input_col, preview_col = st.columns([1, 1.25], gap="large")

with input_col:
    st.subheader("🧭 1. Input Data Batuan")
    selected_name = st.selectbox("Pilihan cepat batuan", list(rock_by_name.keys()))
    default_grain_idx = default_wentworth_index(rock_by_name[selected_name]["grain_size"])

    with st.form("rock_form"):
        rock_name = st.selectbox(
            "Nama Batuan Sedimen",
            list(rock_by_name.keys()),
            index=list(rock_by_name.keys()).index(selected_name),
            help="Pilih jenis batuan yang ingin divisualisasikan."
        )
        grain_size_selected = st.selectbox(
            "Ukuran Butir (Skala Wentworth, 1922)",
            WENTWORTH_SCALE,
            index=default_grain_idx,
            help="Pilih kelas ukuran butir berdasarkan klasifikasi Wentworth (1922)."
        )
        thickness = st.number_input("Ketebalan Lapisan (m)", min_value=0.5, max_value=50.0, value=2.5, step=0.5)
        structure_label = st.selectbox("Struktur Sedimen", list(STRUCTURES.keys()))
        submitted = st.form_submit_button("Tampilkan Litologi", type="primary", use_container_width=True)
    if submitted:
        st.session_state["active_rock"] = rock_name
        st.session_state["active_grain"] = grain_size_selected

    with st.expander("＋ Tambahkan jenis batuan ke database"):
        with st.form("new_rock_form"):
            new_name = st.text_input("Nama batuan")
            new_english = st.text_input("Nama bahasa Inggris")
            new_color = st.color_picker("Warna litologi", "#D9C28F")
            new_grain = st.selectbox("Ukuran butir (Skala Wentworth, 1922)", WENTWORTH_SCALE)
            new_comp = st.text_input("Komposisi utama")
            new_env = st.text_input("Lingkungan pengendapan")
            new_desc = st.text_area("Deskripsi singkat")
            add_new = st.form_submit_button("Simpan jenis batuan")
        if add_new:
            if not new_name.strip():
                st.error("Nama batuan wajib diisi.")
            else:
                try:
                    add_rock(new_name.strip(), new_english.strip(), new_color, new_grain,
                             new_comp.strip(), new_env.strip(), new_desc.strip())
                    st.success("Jenis batuan berhasil disimpan ke SQLite.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Nama batuan tersebut sudah ada di database.")

with preview_col:
    st.subheader("🎨 2. Hasil Visualisasi Litologi")
    active_name = st.session_state.get("active_rock", rocks[0]["name"])
    active = rock_by_name.get(active_name, rocks[0])
    active_grain = st.session_state.get("active_grain", active["grain_size"])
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
        st.markdown(f"**Ukuran butir (Wentworth, 1922)**  \n{active_grain}")
    with detail2:
        st.markdown(f"**Komposisi utama**  \n{active['composition']}")
        st.markdown(f"**Lingkungan pengendapan**  \n{active['environment']}")
    if st.button("+ Tambahkan ke Kolom Stratigrafi", type="secondary", use_container_width=True):
        add_layer(active, thickness, STRUCTURES[structure_label], grain_size_selected)
        st.success(f"{active['name']} ({grain_size_selected}) ditambahkan ke kolom stratigrafi.")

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
        g_size = layer["grain_size"] or rock["grain_size"]
        # Skala visual dibatasi agar kolom tetap muat pada halaman.
        height_px = max(34, min(120, float(layer["thickness"]) / max(total_thickness, 1) * 360))
        layer_html.append(
            f'<div class="strat-layer" title="{layer["rock_name"]} · {layer["thickness"]} m · {g_size}" '
            f'style="height:{height_px:.0f}px;background-color:{rock["color"]};'
            f'background-image:{pat};">{layer["rock_name"]}<br>{layer["thickness"]:g} m</div>'
        )
    st.markdown('<div class="strat-wrap"><div class="strat-column">' + "".join(layer_html) + '</div></div>',
                unsafe_allow_html=True)
    st.markdown(f"**Jumlah lapisan:** {len(layers)} &nbsp; · &nbsp; **Total ketebalan:** {total_thickness:g} m")
    with st.expander("Lihat detail lapisan tersimpan"):
        for index, layer in enumerate(layers, start=1):
            g_size = layer["grain_size"] or "-"
            st.write(f"{index}. {layer['rock_name']} — {layer['thickness']:g} m — {layer['structure']} — {g_size}")

st.divider()
st.markdown('<p class="small-muted">LithoGen · Data disimpan secara lokal pada file <code>lithogen.db</code>.</p>',
            unsafe_allow_html=True)
