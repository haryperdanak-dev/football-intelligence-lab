# Football Intelligence Lab ⚽

Portfolio project untuk membandingkan performa dua tim dalam pertandingan sepak bola menggunakan **StatsBomb Open Data**.

## Fitur V1
- Pilih kompetisi, musim, dan pertandingan yang tersedia dalam dataset terbuka.
- Bandingkan gol, tembakan, xG, jumlah passing, dan akurasi passing.
- Lihat shot map kedua tim dalam satu lapangan.
- Dark professional theme dengan aksen hijau dan oranye.

## Jalankan di komputer
```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Koneksi internet diperlukan untuk mengunduh data pertandingan melalui `statsbombpy`. Hanya pertandingan yang tersedia di StatsBomb Open Data yang dapat dipilih.

## Definisi
- **xG**: jumlah probabilitas gol dari tembakan menurut model StatsBomb.
- **Akurasi passing**: passing tanpa outcome gagal dibagi total event passing.
- **Shot map**: lokasi event tembakan, bukan lokasi bola hasil tracking per frame. Arah serangan belum dinormalisasi.
- **Possession** belum ditampilkan karena event data tidak setara dengan tracking possession per frame.

## Rencana pengembangan
1. Memperbaiki visual lapangan dan menambah filter.
2. Analisis area serangan dan passing network.
3. Membangun model prediksi dengan validasi terpisah.

## Data dan atribusi
Data berasal dari **StatsBomb Open Data**. Saat mempublikasikan hasil, ikuti ketentuan penggunaan dan atribusi StatsBomb, termasuk logo jika diwajibkan. Jangan mengunggah data pertandingan dari kompetisi Metrica tanpa izin.
