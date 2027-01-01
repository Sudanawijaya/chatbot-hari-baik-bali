# Chatbot Hari Baik Bali

Chatbot kalender Bali yang bisa ditanya dengan bahasa sehari-hari, misalnya "kapan purnama berikutnya?" atau "apakah 13 Januari 2027 baik untuk menikah?".

LLM pandai memahami kalimat, tetapi lemah dalam menghitung tanggal. Karena itu, tugasnya dibagi:

- **LLM (Gemini)** memahami pertanyaan, memilih alat, dan menyusun jawaban.
- **Mesin kalender** menghitung tanggal dan menilai hari baik dengan rumus.
- **RAG** mengambil penjelasan makna dari dokumen.
- **Pemeriksa** mencocokkan setiap tanggal pada jawaban dengan hasil hitungan. Kalau tidak cocok, jawaban diperbaiki atau ditolak.

<img src="docs/arsitektur.png" alt="Arsitektur sistem: pertanyaan, LLM, tiga alat, LLM, pemeriksa tanggal, jawaban" width="480">

## Contoh hasil mesin

Tabel ini adalah keluaran mesin kalender, bukan jawaban LLM.

| Pertanyaan | Hasil |
| --- | --- |
| Nyepi 2027 | Senin, 8 Maret 2027 |
| Otonan kelahiran 12 Maret 2003 | Buda Paing Wayang, berikutnya Rabu, 5 Mei 2027 |
| Menikah pada 13 Januari 2027 | Dihindari: masa Uncal Balung, sasih Kawolu, penanggal 6 |
| Menikah pada 17 Maret 2027 | Lolos aturan: hari Rabu, sasih Kadasa, penanggal 10 |

## Menjalankan

[Buka notebook di Google Colab](https://colab.research.google.com/github/Sudanawijaya/chatbot-hari-baik-bali/blob/main/chatbot-hari-baik-bali.ipynb) atau [lihat isinya di GitHub](chatbot-hari-baik-bali.ipynb). Notebook sudah memuat kode dan data.

1. Untuk memakai Gemini, simpan kunci API di menu **Secrets** Colab dengan nama `GOOGLE_API_KEY` dan aktifkan akses untuk notebook ini. Jangan tempel kunci di sel kode.
2. Jalankan sel dari atas ke bawah.
3. Coba tanyakan “Kapan Nyepi 2027?” dan bandingkan tanggalnya dengan [contoh hasil mesin](#contoh-hasil-mesin).

Mesin kalender bisa diuji tanpa kunci API dan tanpa memasang pustaka apa pun:

```bash
python -m unittest discover tests -v
```

## Status pengujian

| Bagian | Status |
| --- | --- |
| Mesin kalender terhadap kalender terbit 2027 | 86 dari 86 tanggal cocok |
| Pemeriksa terhadap tanggal salah dalam format baku | 1.050 dari 1.050 tertangkap |
| Perbandingan LLM, RAG, dan sistem lengkap (60 pertanyaan) | Belum dijalankan |
| RAGAS (14 pertanyaan makna) | Belum dijalankan |
| Validasi ahli wariga | Belum dilakukan |

Alur LLM baru diuji dengan server tiruan, belum dengan Gemini yang sebenarnya.

## Batasan proyek

- Proyek ini adalah purwarupa yang dijalankan di Google Colab. Deployment ke server publik berada di luar cakupan.
- Aturan hari baik hanya tersedia untuk menikah, ngaben, dan memulai usaha.
- Purnama, tilem, dan sasih tersedia untuk 2004 sampai 2060. Yang sudah dicocokkan dengan kalender terbit baru tahun 2027.
- Hasilnya adalah pilihan awal dan tidak menggantikan keputusan sulinggih atau ahli wariga.

## Keterbatasan

- Aturan hari baik berasal dari tiga sumber daring dan belum diperiksa ahli wariga.
- Kecocokan 86 dari 86 belum sepenuhnya independen. Pustaka acuan rumus sasih pernah divalidasi dengan situs yang sama dengan kunci uji.
- Pemeriksa belum mengenali tanggal yang ditulis dengan kata, seperti "dua hari lagi", dan belum memeriksa apakah nama rahinan cocok dengan tanggalnya. Dua contohnya dicatat sebagai `expectedFailure` di `tests/`.
- Kunci hari baik pada pertanyaan uji berasal dari mesin yang sama. Pengujian itu mengukur apakah LLM setia pada mesin, bukan apakah hari baiknya benar.
- Acuan RAGAS disusun dari sumber yang sama dengan korpus, dan pertanyaan ujinya belum berasal dari pengguna asli.

## Susunan

| Berkas | Isi |
| --- | --- |
| `haribaik/kalender.py` | Pawukon, sasih, purnama, tilem, rahinan |
| `haribaik/dewasa.py` | Aturan menikah, ngaben, dan memulai usaha beserta sumbernya |
| `haribaik/alat.py` | Alat yang boleh dipanggil LLM |
| `haribaik/periksa.py` | Pemeriksa tanggal dalam jawaban |
| `haribaik/rag.py` | Korpus, FAISS, dan BM25 |
| `haribaik/llm.py` | Mode `llm`, `rag`, dan `lengkap` |
| `haribaik/uji.py` | Pengujian, McNemar, dan RAGAS |
| `data/` | Ringkasan aturan, kunci kalender 2027, 60 pertanyaan uji |
| `tests/` | Tes mesin kalender, aturan, dan pemeriksa |

## Rujukan

Algoritme sasih mengacu pada [balinese-date-js-lib](https://github.com/peradnya/balinese-date-js-lib) (Apache 2.0). Kunci kalender berasal dari [kalenderbali.org](https://kalenderbali.org/kalender-bali-2027.php). Sumber aturan hari baik tercantum di `haribaik/dewasa.py`. Artikel Wikipedia yang diunduh notebook berlisensi CC BY-SA 4.0.
