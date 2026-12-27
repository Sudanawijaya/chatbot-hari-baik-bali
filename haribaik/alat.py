"""Alat yang boleh dipanggil LLM. Semua keluaran berupa dict sederhana, semua tanggal berformat ISO dan teks."""
from __future__ import annotations
from datetime import date, timedelta
from . import kalender as K, dewasa as D

class SalahMasukan(ValueError): pass

def _tgl(s, nama='tanggal'):
    try: return date.fromisoformat(str(s)[:10])
    except ValueError: raise SalahMasukan(f'{nama} "{s}" tidak ada di kalender. Pakai format YYYY-MM-DD.')

def _rentang(dari, sampai, maks=1100):
    a, b = _tgl(dari, 'dari'), _tgl(sampai, 'sampai')
    if b < a: raise SalahMasukan('Tanggal sampai lebih awal daripada tanggal dari.')
    if (b - a).days > maks: raise SalahMasukan('Rentang terlalu panjang, maksimal sekitar tiga tahun.')
    return a, b

def _butir(t: date, **tambah):
    h = K.hari(t)
    d = {'iso': t.isoformat(), 'tanggal': K.tulis(t), 'weton': h.weton, 'wuku': h.nama_wuku}
    if h.sasih is not None: d['sasih'] = f'{h.nama_sasih}, {h.teks_tithi}'
    r = K.rahinan(t)
    if r: d['rahinan'] = list(r)
    return d | tambah

def _urip(tanggal_lahir=None, weton_lahir=None):
    if tanggal_lahir: return K.hari(_tgl(tanggal_lahir, 'tanggal_lahir')).urip
    if weton_lahir:
        kata = {k.capitalize() for k in weton_lahir.replace(',', ' ').split()}
        s = next((i for i in range(7) if K.HARI[i] in kata or K.SAPTAWARA[i] in kata), None)
        p = next((i for i, x in enumerate(K.PANCAWARA) if x in kata), None)
        if s is None or p is None: raise SalahMasukan('Weton harus memuat hari dan pancawara, misalnya "Senin Kliwon".')
        return K.URIP_SAPTA[s] + K.URIP_PANCA[p]
    return None


def cari_rahinan(nama, dari, sampai, jumlah=40):
    if nama not in K.CARI: raise SalahMasukan(f'Rahinan "{nama}" tidak dikenal.')
    a, b = _rentang(dari, sampai)
    if nama in K.PERLU_SASIH and (a < K.AWAL_SASIH or b > K.AKHIR_SASIH):
        raise SalahMasukan(f'{nama} hanya bisa dihitung untuk tahun 2004 sampai 2060.')
    ada = [t for t in K.rentang(a, b) if K.CARI[nama](t)]
    return {'nama': nama, 'dari': a.isoformat(), 'sampai': b.isoformat(), 'total': len(ada), 'hasil': [_butir(t) for t in ada[:max(1, int(jumlah))]]}

def daftar_rahinan(dari, sampai):
    a, b = _rentang(dari, sampai, 93)
    return {'dari': a.isoformat(), 'sampai': b.isoformat(), 'hasil': [_butir(t) for t in K.rentang(a, b) if K.rahinan(t)]}

def detail_tanggal(tanggal):
    t = _tgl(tanggal); h = K.hari(t)
    return _butir(t, triwara=K.TRIWARA[h.tri], ingkel=K.INGKEL[h.ingkel], urip=h.urip, saka=h.saka)

def hitung_otonan(tanggal_lahir, mulai, jumlah=3):
    l, m = _tgl(tanggal_lahir, 'tanggal_lahir'), _tgl(mulai, 'mulai')
    ke = max(1, -(-(m - l).days // 210))
    return {'lahir': _butir(l), 'hasil': [_butir(l + timedelta(210 * (ke + i)), otonan_ke=ke + i) for i in range(min(10, max(1, int(jumlah))))],
            'catatan': 'Hari Bali secara tradisi berganti saat matahari terbit, jadi kelahiran dini hari bisa mundur satu hari.'}

def _sumber(kode): return [{'nama': D.SUMBER[s][0], 'url': D.SUMBER[s][1]} for s in D.KEGIATAN[kode].sumber]

def _periksa_kegiatan(kegiatan, tanggal_lahir, weton_lahir):
    if kegiatan not in D.KEGIATAN: raise SalahMasukan('Aturan hari baik baru tersedia untuk: menikah, ngaben, usaha.')
    u = _urip(tanggal_lahir, weton_lahir)
    if D.KEGIATAN[kegiatan].perlu_lahir and u is None: raise SalahMasukan('Untuk memulai usaha perlu tanggal lahir atau weton. Tanyakan ke pengguna.')
    return u

def cari_hari_baik(kegiatan, dari, sampai, tanggal_lahir=None, weton_lahir=None, hanya_hari=None, jumlah=10):
    u = _periksa_kegiatan(kegiatan, tanggal_lahir, weton_lahir); a, b = _rentang(dari, sampai)
    if a < K.AWAL_SASIH or b > K.AKHIR_SASIH: raise SalahMasukan('Hari baik hanya bisa dihitung untuk tahun 2004 sampai 2060.')
    saring = {x.capitalize() for x in (hanya_hari or [])}
    r = [(t, n) for t, n in D.cari(kegiatan, a, b, u) if not saring or K.hari(t).hari in saring]
    k = D.KEGIATAN[kegiatan]
    return {'kegiatan': k.nama, 'dari': a.isoformat(), 'sampai': b.isoformat(), 'total': len(r),
            'hasil': [_butir(t, alasan=n.dukung, catatan=n.catat) for t, n in r[:max(1, int(jumlah))]], 'keterbatasan': k.luput, 'sumber': _sumber(kegiatan)}

def nilai_tanggal(kegiatan, tanggal, tanggal_lahir=None, weton_lahir=None):
    u = _periksa_kegiatan(kegiatan, tanggal_lahir, weton_lahir); t = _tgl(tanggal)
    if not K.AWAL_SASIH <= t <= K.AKHIR_SASIH: raise SalahMasukan('Hari baik hanya bisa dinilai untuk tahun 2004 sampai 2060.')
    k = D.KEGIATAN[kegiatan]; n = k.nilai(K.hari(t), u)
    d = {'kegiatan': k.nama, **_butir(t), 'penilaian': 'lolos aturan' if n.lolos else 'dihindari',
         'alasan_dihindari': [{'alasan': a, 'sumber': D.SUMBER[s][0]} for a, s in n.tolak], 'pendukung': n.dukung, 'catatan': n.catat, 'keterbatasan': k.luput}
    if not n.lolos:
        d['pilihan_berikutnya'] = [_butir(x) for x, _ in sorted(D.cari(kegiatan, t + timedelta(1), min(t + timedelta(500), K.AKHIR_SASIH), u), key=lambda x: x[0])[:3]]
    return d


_T = {'type': 'string', 'description': 'Format YYYY-MM-DD'}
_KEG = {'type': 'string', 'enum': list(D.KEGIATAN)}
_LAHIR = {'tanggal_lahir': _T | {'description': 'Tanggal lahir YYYY-MM-DD, hanya untuk kegiatan usaha'}, 'weton_lahir': {'type': 'string', 'description': 'Misalnya "Senin Kliwon", bila tanggal lahir tidak diketahui'}}
def _skema(wajib, **sifat): return {'type': 'object', 'properties': sifat, 'required': wajib}

DEKLARASI = [
    ('cari_rahinan', 'Mencari tanggal satu jenis rahinan atau hari raya Bali dalam suatu rentang.', _skema(['nama', 'dari', 'sampai'], nama={'type': 'string', 'enum': list(K.CARI)}, dari=_T, sampai=_T, jumlah={'type': 'integer', 'description': 'Batas hasil. Isi 1 untuk "berikutnya".'})),
    ('daftar_rahinan', 'Semua rahinan dalam rentang paling lama tiga bulan.', _skema(['dari', 'sampai'], dari=_T, sampai=_T)),
    ('detail_tanggal', 'Weton, wuku, sasih, urip, ingkel, dan rahinan pada satu tanggal.', _skema(['tanggal'], tanggal=_T)),
    ('hitung_otonan', 'Weton kelahiran dan tanggal otonan berikutnya.', _skema(['tanggal_lahir', 'mulai'], tanggal_lahir=_T, mulai=_T | {'description': 'Hari ini, atau awal rentang yang ditanya'}, jumlah={'type': 'integer'})),
    ('cari_hari_baik', 'Mencari tanggal yang lolos aturan dewasa ayu untuk menikah, ngaben, atau memulai usaha.', _skema(['kegiatan', 'dari', 'sampai'], kegiatan=_KEG, dari=_T, sampai=_T, **_LAHIR, hanya_hari={'type': 'array', 'items': {'type': 'string', 'enum': K.HARI}, 'description': 'Batasi hari tertentu, misalnya ["Sabtu","Minggu"] untuk akhir pekan'}, jumlah={'type': 'integer'})),
    ('nilai_tanggal', 'Menilai apakah satu tanggal baik untuk suatu kegiatan, beserta alasan dan sumbernya.', _skema(['kegiatan', 'tanggal'], kegiatan=_KEG, tanggal=_T, **_LAHIR)),
    ('cari_dokumen', 'Mencari penjelasan makna, istilah, atau alasan di dokumen wariga. Tidak untuk mencari tanggal.', _skema(['kueri'], kueri={'type': 'string'}))]
FUNGSI = {f.__name__: f for f in (cari_rahinan, daftar_rahinan, detail_tanggal, hitung_otonan, cari_hari_baik, nilai_tanggal)}

def jalankan(nama, argumen, rag=None):
    """Menjalankan satu alat. Kesalahan dikembalikan sebagai teks supaya LLM bisa memperbaiki panggilannya."""
    try:
        if nama == 'cari_dokumen':
            if rag is None: return {'galat': 'Pencarian dokumen tidak tersedia.'}
            return {'hasil': [{'teks': p['teks'], 'judul': p['judul'], 'url': p.get('url', '')} for p in rag.cari(argumen.get('kueri', ''))]}
        if nama not in FUNGSI: return {'galat': f'Alat {nama} tidak ada.'}
        return FUNGSI[nama](**argumen)
    except (SalahMasukan, TypeError, ValueError) as e:
        return {'galat': str(e)}
