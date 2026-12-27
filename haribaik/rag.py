"""Korpus dan pencarian dokumen: gabungan kemiripan makna (E5 + FAISS) dan kata kunci (BM25)."""
from __future__ import annotations
import json, re, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np

ARTIKEL_WIKI = ['Kalender Bali', 'Wuku', 'Galungan', 'Hari raya Kuningan', 'Nyepi', 'Saraswati (hari raya)', 'Siwaratri', 'Pagerwesi',
                'Tumpek', 'Ngaben', 'Hari raya Hindu', 'Daftar Hari Raya Hindu di Indonesia', 'Agama Hindu Bali']


def baca_jsonl(berkas):
    return [json.loads(b) for b in Path(berkas).read_text(encoding='utf-8').splitlines() if b.strip()]


def ambil_wikipedia(folder, judul=ARTIKEL_WIKI):
    """Mengunduh artikel Wikipedia Indonesia (CC BY-SA 4.0) sekali saja. Nomor revisi disimpan agar penelitian bisa diulang."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); hasil = []
    for j in judul:
        f = folder / (re.sub(r'\W+', '_', j) + '.json')
        if not f.exists():
            q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'formatversion': 2, 'redirects': 1, 'titles': j, 'prop': 'extracts|revisions', 'explaintext': 1, 'rvprop': 'ids|timestamp'})
            r = urllib.request.Request('https://id.wikipedia.org/w/api.php?' + q, headers={'User-Agent': 'penelitian-hari-baik-bali/0.1 (proyek mahasiswa)'})
            try: h = json.load(urllib.request.urlopen(r, timeout=30))['query']['pages'][0]
            except Exception as e: print('gagal mengunduh', j, e); continue
            if h.get('missing') or not h.get('extract'): print('tidak ada artikel:', j); continue
            rev = h['revisions'][0]
            f.write_text(json.dumps({'judul': h['title'], 'teks': h['extract'], 'url': f"https://id.wikipedia.org/w/index.php?oldid={rev['revid']}", 'lisensi': 'CC BY-SA 4.0', 'revisi': rev['timestamp']}, ensure_ascii=False), encoding='utf-8')
            time.sleep(0.5)
        hasil.append(json.loads(f.read_text(encoding='utf-8')))
    return hasil


def baca_folder(folder):
    """Dokumen tambahanmu: .pdf, .txt, .md. Pastikan kamu berhak memakainya."""
    hasil = []
    for f in sorted(Path(folder).glob('**/*')):
        if f.suffix.lower() == '.pdf':
            from pypdf import PdfReader
            teks = '\n\n'.join(h.extract_text() or '' for h in PdfReader(str(f)).pages)
            if len(teks.strip()) < 200: print('hampir tidak ada teks, mungkin hasil pindaian:', f.name); continue
        elif f.suffix.lower() in ('.txt', '.md'): teks = f.read_text(encoding='utf-8')
        else: continue
        hasil.append({'judul': f.stem, 'teks': teks, 'url': '', 'lisensi': 'milik pengguna'})
    return hasil


def potong(dok, ukuran=900, tindih=150):
    """Memotong per paragraf. Bagian referensi dan pranala Wikipedia dibuang."""
    teks = re.split(r'\n=+\s*(?:Referensi|Pranala luar|Lihat pula|Catatan kaki)\s*=+', dok['teks'])[0]
    par, potongan, kini = [p.strip() for p in re.split(r'\n\s*\n|\n(?==)', teks) if p.strip()], [], ''
    for p in par:
        while len(p) > ukuran:
            i = p.rfind('. ', 0, ukuran) + 1 or ukuran
            if kini: potongan.append(kini); kini = ''
            potongan.append(p[:i].strip()); p = p[max(i - tindih, 1):].strip()
        if len(kini) + len(p) > ukuran: potongan.append(kini); kini = kini[-tindih:].split(' ', 1)[-1] + '\n' + p
        else: kini = (kini + '\n' + p).strip()
    if kini: potongan.append(kini)
    return [{k: v for k, v in dok.items() if k != 'teks'} | {'teks': t} for t in potongan if len(t) > 40]


def _kata(s): return re.findall(r'[a-z0-9]+', s.lower())


class E5:
    """Embedding multibahasa kecil, cukup ringan untuk CPU Colab."""
    def __init__(self, nama='intfloat/multilingual-e5-small'):
        from sentence_transformers import SentenceTransformer
        self.nama, self.m = nama, SentenceTransformer(nama)
    def dokumen(self, t): return self.m.encode(['passage: ' + x for x in t], normalize_embeddings=True)
    def kueri(self, t): return self.m.encode(['query: ' + x for x in t], normalize_embeddings=True)


class Pencari:
    def __init__(self, dokumen, embedding, k=4):
        import faiss
        from rank_bm25 import BM25Okapi
        self.potongan = [p for d in dokumen for p in potong(d)]
        self.emb, self.k = embedding, k
        v = np.asarray(embedding.dokumen([p['judul'] + '. ' + p['teks'] for p in self.potongan]), dtype='float32')
        self.indeks = faiss.IndexFlatIP(v.shape[1]); self.indeks.add(v)
        self.bm25 = BM25Okapi([_kata(p['judul'] + ' ' + p['teks']) for p in self.potongan])

    def cari(self, kueri, k=None, luas=20):
        """Reciprocal rank fusion dari dua urutan."""
        k, n = k or self.k, min(luas, len(self.potongan))
        a = self.indeks.search(np.asarray(self.emb.kueri([kueri]), dtype='float32'), n)[1][0]
        s = self.bm25.get_scores(_kata(kueri)); b = [i for i in np.argsort(-s)[:n] if s[i] > 0]
        skor = {}
        for urut in (a, b):
            for r, i in enumerate(urut): skor[int(i)] = skor.get(int(i), 0) + 1 / (60 + r)
        return [self.potongan[i] | {'skor': round(skor[i], 5)} for i in sorted(skor, key=skor.get, reverse=True)[:k]]
