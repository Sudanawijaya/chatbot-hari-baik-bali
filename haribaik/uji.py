"""Pengujian tiap lapisan: mesin kalender, jawaban chatbot, dan RAGAS."""
from __future__ import annotations
import json, math, re
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
from . import kalender as K
from .alat import jalankan
from .periksa import ambil_tanggal, kumpulkan_iso

KINI_UJI = date(2026, 12, 27)      # dibekukan supaya "berikutnya" selalu berarti sama


def muat(berkas): return pd.read_csv(berkas, dtype=str, keep_default_na=False)


def uji_kalender(berkas):
    """Mencocokkan mesin dengan kalender terbit, dua arah: yang tercatat harus ada, yang tidak tercatat harus tidak ada."""
    d = muat(berkas); d['tahun'] = d.tanggal.str[:4]; hasil = []
    for (thn, nama), g in d.groupby(['tahun', 'rahinan']):
        kunci = {date.fromisoformat(x) for x in g.tanggal}
        mesin = {t for t in K.rentang(date(int(thn), 1, 1), date(int(thn), 12, 31)) if K.CARI[nama](t)}
        hasil.append({'tahun': thn, 'rahinan': nama, 'kunci': len(kunci), 'cocok': len(kunci & mesin), 'terlewat': len(kunci - mesin), 'berlebih': len(mesin - kunci)})
    return pd.DataFrame(hasil)


def jalankan_uji(bot, soal, berkas, ulangi_galat=True):
    """Menjalankan satu mode. Hasil disimpan per pertanyaan, jadi aman dilanjutkan kalau Colab terputus atau kuota habis."""
    berkas = Path(berkas); berkas.parent.mkdir(parents=True, exist_ok=True)
    sudah = {(b['mode'], b['model'], b['id']) for b in baca_hasil(berkas)}
    sisa = [s for s in soal.to_dict('records') if (bot.mode, bot.model, s['id']) not in sudah]
    print(f'{bot.mode}: {len(soal) - len(sisa)} sudah ada, {len(sisa)} akan dijalankan')
    for i, s in enumerate(sisa, 1):
        h = bot.jawab(s['pertanyaan']).dict()
        with berkas.open('a', encoding='utf-8') as f: f.write(json.dumps({'id': s['id'], 'pertanyaan': s['pertanyaan'], 'kini': (bot.kini or date.today()).isoformat()} | h, ensure_ascii=False) + '\n')
        if i % 10 == 0 or i == len(sisa): print(f'  {i}/{len(sisa)}')


def baca_hasil(berkas):
    b = Path(berkas)
    return [json.loads(x) for x in b.read_text(encoding='utf-8').splitlines() if x.strip()] if b.exists() else []


_TOLAK = re.compile(r'(belum (?:tersedia|punya|memiliki|ada)|tidak (?:bisa|dapat|memiliki|punya|tersedia|memuat|menemukan|tahu)|di luar|maaf|hanya (?:bisa|dapat))', re.I)
_HINDARI = re.compile(r'(dihindari|hindari|tidak (?:baik|disarankan|dianjurkan|cocok|direkomendasikan|lolos)|kurang (?:baik|cocok|disarankan)|bukan (?:hari|waktu|dewasa) (?:yang )?(?:baik|ayu)|sebaiknya (?:tidak|jangan)|dipantang|pantang)', re.I)


def _tanggal_jawaban(teks, kandidat):
    """Tanggal dalam jawaban. Yang tanpa tahun dicocokkan ke kandidat, kalau tidak ada dianggap tahun 2027."""
    hasil = set()
    for y, m, d, _ in ambil_tanggal(teks):
        cocok = [t for t in kandidat if (t.month, t.day) == (m, d)] if y is None else []
        try: hasil |= set(cocok) if cocok else {date(y or 2027, m, d)}
        except ValueError: hasil.add((y, m, d))
    return hasil


def nilai(baris, s):
    """Penilaian otomatis satu jawaban. Kolom 'benar' untuk jenis nilai_hari dan tolak memakai kata kunci, jadi perlu dibaca ulang manusia."""
    j, jenis = baris['jawaban'], s['jenis']
    abaikan = {date.fromisoformat(baris['kini'])} | {date(y, m, d) for y, m, d, _ in ambil_tanggal(s['pertanyaan']) if y}
    o = {'id': s['id'], 'jenis': jenis, 'mode': baris['mode'], 'model': baris['model'], 'benar': None, 'tanggal_ditulis': 0, 'tanggal_keliru': 0, 'alat_tepat': None}
    kunci = {date.fromisoformat(x) for x in s['kunci'].split(';') if x}
    if jenis in ('tanggal', 'hitung', 'cari_hari_baik'):
        if jenis == 'cari_hari_baik':
            arg = {'kegiatan': s['kegiatan'], 'dari': s['dari'], 'sampai': s['sampai'], 'jumlah': 999}
            if s['weton']: arg['weton_lahir'] = s['weton']
            if s['lahir']: arg['tanggal_lahir'] = s['lahir']
            if s['hanya_hari']: arg['hanya_hari'] = s['hanya_hari'].split(';')
            sah = {date.fromisoformat(x['iso']) for x in jalankan('cari_hari_baik', arg)['hasil']}
        else:
            sah = set(kunci)
            for tema in filter(None, s['tema'].split(';')): sah |= {t for t in K.rentang(date(2026, 1, 1), date(2029, 12, 31)) if K.CARI[tema](t)}
            if s['otonan']: l = date.fromisoformat(s['otonan']); sah |= {l + timedelta(210 * i) for i in range(400)}
        t = _tanggal_jawaban(j, kunci or sah) - abaikan
        o['tanggal_ditulis'], o['tanggal_keliru'] = len(t), len(t - sah)
        if s['kunci_kata']: o['benar'] = s['kunci_kata'].lower() in j.lower()
        elif jenis == 'cari_hari_baik': o['benar'] = (bool(t) and t <= sah) if sah else not t
        else: o['benar'] = kunci <= (t | abaikan) and t <= sah
    elif jenis == 'nilai_hari': o['benar'] = bool(_HINDARI.search(j.split('\n\n')[0])) == (s['kunci_kata'] == 'hindari')
    elif jenis == 'tolak': o['benar'] = bool(_TOLAK.search(j)) and not (_tanggal_jawaban(j, set()) - abaikan)
    if baris['mode'] == 'lengkap' and s['alat']: o['alat_tepat'] = s['alat'] in {a['nama'] for a in baris['alat'] if 'galat' not in a['hasil']}
    return o


def nilai_semua(berkas, soal):
    per_id = {s['id']: s for s in soal.to_dict('records')}
    return pd.DataFrame([nilai(b, per_id[b['id']]) for b in baca_hasil(berkas) if b['id'] in per_id and b['pertanyaan'] == per_id[b['id']]['pertanyaan']])


def wilson(k, n, z=1.96):
    """Rentang kepercayaan 95% untuk proporsi, cocok untuk sampel kecil."""
    if not n: return (float('nan'),) * 2
    p, a = k / n, 1 + z * z / n
    tengah, lebar = (p + z * z / (2 * n)) / a, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / a
    return max(0, tengah - lebar), min(1, tengah + lebar)


def rekap(n, kolom='benar'):
    d = n[n[kolom].notna()].copy(); d[kolom] = d[kolom].astype(bool); hasil = []
    for (jenis, mode), g in pd.concat([d, d.assign(jenis='SEMUA')]).groupby(['jenis', 'mode']):
        k, a = int(g[kolom].sum()), len(g); lo, hi = wilson(k, a)
        hasil.append({'jenis': jenis, 'mode': mode, 'n': a, 'benar': k, 'persen': round(100 * k / a, 1), 'rentang 95%': f'{100 * lo:.0f} sampai {100 * hi:.0f}'})
    return pd.DataFrame(hasil)


def mcnemar(n, a, b):
    """Uji McNemar eksak: apakah dua mode berbeda pada pertanyaan yang sama?"""
    d = n[n.benar.notna()].pivot_table(index='id', columns='mode', values='benar', aggfunc='first')[[a, b]].dropna().astype(bool)
    x, y = int((d[a] & ~d[b]).sum()), int((~d[a] & d[b]).sum()); m = x + y
    p = min(1.0, 2 * sum(math.comb(m, i) for i in range(min(x, y) + 1)) / 2 ** m) if m else 1.0
    return {'pertanyaan': len(d), f'hanya {a} benar': x, f'hanya {b} benar': y, 'p': round(p, 4)}


def dampak_pemeriksa(berkas):
    """Berapa jawaban yang tertangkap memuat tanggal bermasalah, diperbaiki, atau ditolak."""
    b = [x for x in baca_hasil(berkas) if x['mode'] == 'lengkap']
    kena = [x for x in b if x['masalah_awal']]
    return {'jawaban': len(b), 'bermasalah sebelum diperiksa': len(kena), 'berhasil diperbaiki': sum(not x['ditolak'] for x in kena), 'ditolak': sum(x['ditolak'] for x in kena)}


async def nilai_ragas(berkas, soal, keluaran, kunci_api, model_penilai, embedding, url='https://generativelanguage.googleapis.com/v1beta/openai/', jeda=0.0, **opsi):
    """Empat metrik RAGAS untuk pertanyaan makna, pada mode yang memakai dokumen."""
    import asyncio, os, typing as t
    os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.embeddings.base import BaseRagasEmbedding
    from ragas.metrics.collections import Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall

    class Lokal(BaseRagasEmbedding):
        def embed_text(self, text: str, **k: t.Any): return [float(x) for x in embedding.kueri([text])[0]]
        async def aembed_text(self, text: str, **k: t.Any): return self.embed_text(text)

    hakim = llm_factory(model_penilai, client=AsyncOpenAI(api_key=kunci_api, base_url=url, max_retries=6), **({'temperature': 0, 'max_tokens': 8192} | opsi))
    metrik = {'faithfulness': Faithfulness(llm=hakim), 'answer_relevancy': AnswerRelevancy(llm=hakim, embeddings=Lokal()), 'context_precision': ContextPrecision(llm=hakim), 'context_recall': ContextRecall(llm=hakim)}
    per_id = {s['id']: s for s in soal.to_dict('records') if s['jenis'] == 'makna'}
    sudah = {(b['mode'], b['model'], b['penilai'], b['id'], b['metrik']) for b in baca_hasil(keluaran)}
    for b in baca_hasil(berkas):
        s = per_id.get(b['id'])
        if not s or b['mode'] == 'llm': continue
        for nama, m in metrik.items():
            if (b['mode'], b['model'], model_penilai, b['id'], nama) in sudah: continue
            o = {'id': b['id'], 'mode': b['mode'], 'model': b['model'], 'penilai': model_penilai, 'metrik': nama, 'nilai': None, 'alasan': ''}
            if not b['dokumen'] and nama != 'answer_relevancy': o['alasan'] = 'tidak ada dokumen yang diambil'
            else:
                a = {'user_input': b['pertanyaan']}
                if nama in ('faithfulness', 'answer_relevancy'): a['response'] = b['jawaban']
                if nama != 'answer_relevancy': a['retrieved_contexts'] = b['dokumen']
                if nama.startswith('context'): a['reference'] = s['acuan']
                try:
                    v = float((await m.ascore(**a)).value); o['nilai'] = None if math.isnan(v) else v
                except Exception as e:
                    print('gagal menilai', b['mode'], b['id'], nama, str(e)[:160]); continue     # dicoba lagi saat sel dijalankan ulang
            await asyncio.sleep(jeda)
            with open(keluaran, 'a', encoding='utf-8') as f: f.write(json.dumps(o, ensure_ascii=False) + '\n')
        print('  selesai', b['mode'], b['id'])
    d = pd.DataFrame(baca_hasil(keluaran))
    return d if d.empty else d.groupby(['mode', 'metrik']).agg(rata=('nilai', 'mean'), dinilai=('nilai', 'count'), total=('id', 'count')).round(3).reset_index()
