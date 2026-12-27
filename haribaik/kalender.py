"""Mesin kalender Bali. Semua tanggal dihitung dengan rumus, tidak ada yang ditebak.

Algoritme sasih mengacu pada balinese-date-js-lib (peradnya, Apache 2.0).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache

HARI = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu']
BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
SAPTAWARA = ['Redite', 'Soma', 'Anggara', 'Buda', 'Wraspati', 'Sukra', 'Saniscara']
PANCAWARA = ['Umanis', 'Paing', 'Pon', 'Wage', 'Kliwon']
TRIWARA = ['Pasah', 'Beteng', 'Kajeng']
URIP_SAPTA = [5, 4, 3, 7, 8, 6, 9]
URIP_PANCA = [5, 9, 7, 4, 8]
WUKU = ['Sinta', 'Landep', 'Ukir', 'Kulantir', 'Tolu', 'Gumbreg', 'Wariga', 'Warigadean', 'Julungwangi', 'Sungsang',
        'Dungulan', 'Kuningan', 'Langkir', 'Medangsia', 'Pujut', 'Pahang', 'Krulut', 'Merakih', 'Tambir', 'Medangkungan',
        'Matal', 'Uye', 'Menail', 'Prangbakat', 'Bala', 'Ugu', 'Wayang', 'Kelawu', 'Dukut', 'Watugunung']
INGKEL = ['Wong', 'Sato', 'Mina', 'Manuk', 'Taru', 'Buku']
SASIH = ['Kasa', 'Karo', 'Katiga', 'Kapat', 'Kalima', 'Kanem', 'Kapitu', 'Kawolu', 'Kasanga', 'Kadasa', 'Jiyestha', 'Sadha']

PATOK = date(2000, 1, 18)          # Selasa, wuku Langkir, penanggal 12
AWAL_SASIH = date(2004, 1, 1)      # sebelum ini aturan nampih sasih berbeda
AKHIR_SASIH = date(2060, 12, 31)

RAHINAN_PAWUKON = {
    0: 'Banyu Pinaruh', 1: 'Soma Ribek', 2: 'Sabuh Mas', 3: 'Pagerwesi', 13: 'Tumpek Landep', 48: 'Tumpek Wariga',
    67: 'Sugihan Jawa', 68: 'Sugihan Bali', 70: 'Penyekeban Galungan', 71: 'Penyajaan Galungan', 72: 'Penampahan Galungan',
    73: 'Galungan', 74: 'Manis Galungan', 76: 'Pemaridan Guru', 77: 'Ulihan', 78: 'Pemacekan Agung', 82: 'Penampahan Kuningan',
    83: 'Kuningan', 108: 'Pegat Uwakan', 118: 'Tumpek Krulut', 153: 'Tumpek Kandang', 188: 'Tumpek Wayang', 209: 'Saraswati'}


def _deret_sasih():
    """Urutan sasih sejak Kapitu 1925 (Januari 2004), termasuk bulan sisipan (nampih sasih)."""
    hasil, s, saka = [], 6, 1925
    for _ in range(740):
        hasil.append((s, saka, False))
        r = saka % 19
        if (s == 10 and r in (0, 6, 11)) or (s == 11 and r in (3, 8, 14, 16)):
            hasil.append((s, saka, True))
        s = (s + 1) % 12
        if s == 9:
            saka += 1
    return hasil


def _tithi(tgl: date):
    beda = (tgl - PATOK).days
    total = 12 + beda + -(-beda // 63)
    return total, (total % 30) or 30, beda % 63 == 0


_DERET = _deret_sasih()
_BULAN_AWAL = -(-_tithi(AWAL_SASIH)[0] // 30)


@dataclass(frozen=True)
class Hari:
    tgl: date
    pawukon: int
    sapta: int
    panca: int
    tri: int
    wuku: int
    urip: int
    sasih: int | None = None
    nampih: bool = False
    saka: int | None = None
    penanggal: bool | None = None
    ke: int | None = None
    ngunaratri: bool = False
    purnama: bool = False
    tilem: bool = False

    @property
    def hari(self): return HARI[self.sapta]
    @property
    def weton(self): return f'{SAPTAWARA[self.sapta]} {PANCAWARA[self.panca]}'
    @property
    def nama_wuku(self): return WUKU[self.wuku]
    @property
    def ingkel(self): return self.wuku % 6
    @property
    def nama_sasih(self): return None if self.sasih is None else ('Mala ' if self.nampih else '') + SASIH[self.sasih]
    @property
    def teks_tithi(self):
        if self.ke is None: return None
        ganda = f'/{self.ke % 15 + 1}' if self.ngunaratri else ''
        return f"{'penanggal' if self.penanggal else 'pangelong'} {self.ke}{ganda}"


@lru_cache(maxsize=60000)
def hari(tgl: date) -> Hari:
    p = ((tgl - PATOK).days + 86) % 210
    sapta, panca = p % 7, (p + 1) % 5
    dasar = dict(tgl=tgl, pawukon=p, sapta=sapta, panca=panca, tri=p % 3, wuku=p // 7, urip=URIP_SAPTA[sapta] + URIP_PANCA[panca])
    if not AWAL_SASIH <= tgl <= AKHIR_SASIH:
        return Hari(**dasar)
    total, t, ng = _tithi(tgl)
    s, saka, nampih = _DERET[-(-total // 30) - _BULAN_AWAL]
    return Hari(**dasar, sasih=s, saka=saka, nampih=nampih, penanggal=t <= 15, ke=t if t <= 15 else t - 15, ngunaratri=ng,
                purnama=t == 15 or (t == 14 and ng), tilem=t == 30 or (t == 29 and ng))


@lru_cache(maxsize=60000)
def rahinan(tgl: date) -> tuple[str, ...]:
    """Semua rahinan yang jatuh pada satu tanggal."""
    h, r = hari(tgl), []
    if h.sasih is not None:
        if h.purnama: r.append(f'Purnama {h.nama_sasih}')
        if h.tilem: r.append(f'Tilem {h.nama_sasih}')
        satu = timedelta(1)
        besok, kemarin, lusa_lalu = hari(tgl + satu), hari(tgl - satu), hari(tgl - 2 * satu)
        if besok.tilem and besok.sasih == 6: r.append('Siwaratri')
        if h.tilem and h.sasih == 8: r.append('Tawur Kasanga')
        if kemarin.tilem and kemarin.sasih == 8: r.append('Nyepi')
        if lusa_lalu.tilem and lusa_lalu.sasih == 8: r.append('Ngembak Geni')
    p = h.pawukon
    if p in RAHINAN_PAWUKON: r.append(RAHINAN_PAWUKON[p])
    if p % 15 == 8:
        jenis = '' if h.sasih is None else ' Enyitan' if h.penanggal else ' Uwudan'
        r.append('Kajeng Kliwon Pamelastali' if p == 203 else 'Kajeng Kliwon' + jenis)
    if p % 35 == 17: r.append(f'Buda Cemeng {h.nama_wuku}')
    if p % 35 == 23: r.append(f'Anggara Kasih {h.nama_wuku}')
    if p % 35 == 3 and p not in (3, 73, 108): r.append(f'Buda Kliwon {h.nama_wuku}')
    return tuple(r)


# Nama rahinan yang bisa dicari beserta syaratnya
CARI = {
    'Purnama': lambda t: hari(t).purnama, 'Tilem': lambda t: hari(t).tilem,
    'Kajeng Kliwon': lambda t: hari(t).pawukon % 15 == 8,
    'Kajeng Kliwon Enyitan': lambda t: hari(t).pawukon % 15 == 8 and hari(t).penanggal is True,
    'Kajeng Kliwon Uwudan': lambda t: hari(t).pawukon % 15 == 8 and hari(t).penanggal is False,
    'Buda Cemeng': lambda t: hari(t).pawukon % 35 == 17,
    'Buda Kliwon': lambda t: hari(t).pawukon % 35 == 3, 'Anggara Kasih': lambda t: hari(t).pawukon % 35 == 23,
    'Tumpek': lambda t: hari(t).pawukon % 35 == 13,
    **{n: (lambda t, n=n: n in rahinan(t)) for n in ('Siwaratri', 'Tawur Kasanga', 'Nyepi', 'Ngembak Geni')},
    **{n: (lambda t, p=p: hari(t).pawukon == p) for p, n in RAHINAN_PAWUKON.items()}}
PERLU_SASIH = {'Kajeng Kliwon Enyitan', 'Kajeng Kliwon Uwudan', 'Purnama', 'Tilem', 'Siwaratri', 'Tawur Kasanga', 'Nyepi', 'Ngembak Geni'}


def rentang(dari: date, sampai: date):
    for i in range((sampai - dari).days + 1):
        yield dari + timedelta(i)


def tulis(tgl: date) -> str:
    return f'{HARI[(tgl.weekday() + 1) % 7]}, {tgl.day} {BULAN[tgl.month - 1]} {tgl.year}'
