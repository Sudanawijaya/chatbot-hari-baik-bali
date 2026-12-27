# Chatbot Hari Baik Bali

Chatbot kalender Bali dengan tiga bagian: LLM memahami pertanyaan, mesin kalender menghitung tanggal dan hari baik, dan RAG menjelaskan makna. Setiap tanggal yang ditulis LLM diperiksa otomatis. Tanggal yang tidak berasal dari mesin kalender diperbaiki atau ditolak.

## Menjalankan

Buka `chatbot-hari-baik-bali.ipynb` di Google Colab dan jalankan dari atas ke bawah. Notebook itu sudah memuat semua kode dan data. Kunci Gemini disimpan di Secrets Colab dengan nama `GOOGLE_API_KEY`.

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

## Pengujian

1. Mesin kalender dibandingkan dengan kalender terbit: 86 dari 86 tanggal tahun 2027 cocok.
2. Tiga mode menjawab pertanyaan yang sama, lalu dibandingkan dengan uji McNemar.
3. RAGAS menilai jawaban makna: faithfulness, answer relevancy, context precision, context recall.

## Keterbatasan

- Aturan hari baik berasal dari tiga sumber daring dan belum diperiksa ahli wariga.
- Kunci hari baik pada pertanyaan uji berasal dari mesin yang sama. Artinya pengujian itu mengukur apakah LLM setia pada mesin, bukan apakah hari baiknya benar.
- Acuan untuk RAGAS disusun dari sumber yang sama dengan korpus.
- Pertanyaan uji masih contoh, belum pertanyaan asli pengguna.
- Purnama, tilem, dan sasih tersedia untuk 2004 sampai 2060.

## Rujukan

Algoritme sasih mengacu pada [balinese-date-js-lib](https://github.com/peradnya/balinese-date-js-lib) (Apache 2.0). Kunci kalender berasal dari [kalenderbali.org](https://kalenderbali.org/kalender-bali-2027.php). Artikel Wikipedia yang diunduh notebook berlisensi CC BY-SA 4.0.
