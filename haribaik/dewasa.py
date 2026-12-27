"""Aturan dewasa ayu. Setiap alasan membawa kode sumber supaya bisa diperiksa dan diganti ahli wariga."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from . import kalender as K

SUMBER = {
    'be': ('Bali Express, keterangan Gede Marayana (penyusun Kalender Bali)', 'https://baliexpress.jawapos.com/balinese/2111230048/dewasa-pawiwahan-hindari-rangda-tiga-dan-nguncal-balung'),
    'hb': ('Helai Buku, Ala Ayuning Dewasa', 'https://helaibuku.blogspot.com/2020/12/ala-ayuning-dewasa-kumpulan-indik.html'),
    'je': ('Jembrana Express, keterangan dosen wariga STAHN Mpu Kuturan', 'https://jembranaexpress.jawapos.com/taksu/2407180009/ala-ayuning-padewasan-kala-gotongan-dan-semut-sedulur-pantang-untuk-atiwa-tiwa-sangat-cocok-untuk-gotong-royong-dan-organisasi')}


@dataclass
class Nilai:
    tolak: list = field(default_factory=list)    # [(alasan, kode sumber)]
    catat: list = field(default_factory=list)
    dukung: list = field(default_factory=list)
    @property
    def lolos(self): return not self.tolak


RANGDA_TIGA = {'Wariga', 'Warigadean', 'Pujut', 'Pahang', 'Menail', 'Prangbakat'}
RANGDA_BEDA = {'Krulut', 'Merakih'}                      # hanya disebut Helai Buku
WAS = {(4, 0), (4, 5), (10, 0), (10, 6), (22, 0), (22, 6), (28, 0), (28, 6)}   # (wuku, saptawara)

def was_penganten(h): return (h.wuku, h.sapta) in WAS
def uncal_balung(h): return 66 <= h.pawukon <= 108       # Buda Pon Sungsang s.d. Buda Kliwon Pahang
def kala_gotongan(h): return h.urip == 14 and h.sapta in (5, 6, 0)
def semut_sedulur(h): return h.urip == 13 and h.sapta in (5, 6, 0)


def nikah(h: K.Hari, urip_lahir=None) -> Nilai:
    n = Nilai()
    if h.sapta in (0, 2, 6): n.tolak.append((f'Hari {h.hari} dinilai buruk untuk pawiwahan', 'be'))
    else: n.dukung.append(f'Hari {h.hari} baik')
    if h.nama_wuku in RANGDA_TIGA: n.tolak.append((f'Wuku {h.nama_wuku} termasuk Rangda Tiga', 'be'))
    if h.nama_wuku in RANGDA_BEDA: n.catat.append(f'Sebagian sumber memasukkan wuku {h.nama_wuku} ke Rangda Tiga')
    if h.nama_wuku == 'Wayang': n.tolak.append(('Wuku Wayang dianggap cemer untuk pawiwahan', 'be'))
    if h.ingkel == 0: n.tolak.append((f'Ingkel Wong (wuku {h.nama_wuku})', 'be'))
    if was_penganten(h): n.tolak.append(('Was Penganten', 'be'))
    if uncal_balung(h): n.tolak.append(('Masa Uncal Balung', 'be'))
    if h.nampih or h.sasih not in (2, 3, 4, 6, 9): n.tolak.append((f'Sasih {h.nama_sasih} tidak termasuk sasih yang disarankan', 'be'))
    elif h.sasih == 2: n.catat.append('Sasih Katiga dinilai campuran: ada sumber yang menyarankan, ada yang menyebut suka dan duka')
    else: n.dukung.append(f'Sasih {h.nama_sasih} disarankan')
    if h.purnama or h.tilem: n.tolak.append((f"{'Purnama' if h.purnama else 'Tilem'} dihindari untuk pawiwahan", 'hb'))
    elif not h.penanggal: n.tolak.append((f'Pangelong {h.ke} dihindari untuk pawiwahan', 'hb'))
    elif h.ke in (1, 2, 3, 5, 7, 10, 13): n.dukung.append(f'Penanggal {h.ke} baik')
    else: n.tolak.append((f'Penanggal {h.ke} dinilai kurang baik', 'hb'))
    return n


def ngaben(h: K.Hari, urip_lahir=None) -> Nilai:
    n = Nilai()
    if kala_gotongan(h): n.tolak.append(('Kala Gotongan', 'je'))
    if semut_sedulur(h): n.tolak.append(('Semut Sedulur', 'je'))
    if h.tri == 0: n.tolak.append(('Pasah', 'hb'))
    if h.purnama: n.tolak.append(('Purnama', 'hb'))
    if h.tilem: n.tolak.append(('Tilem', 'hb'))
    if h.ke == 14 and not (h.purnama or h.tilem): n.tolak.append(('Purwani (hitungan 14)', 'hb'))
    if uncal_balung(h): n.tolak.append(('Masa Uncal Balung', 'be'))
    if was_penganten(h): n.tolak.append(('Was Penganten', 'hb'))
    if h.sasih in (8, 9, 11): n.tolak.append((f'Sasih {h.nama_sasih} dihindari untuk ngaben', 'hb'))
    lain = [r for r in K.rahinan(h.tgl) if not r.startswith(('Purnama', 'Tilem'))]
    if lain: n.tolak.append((f"Bertepatan dengan rerahinan ({', '.join(lain)})", 'hb'))
    if n.lolos: n.dukung.append('Bebas dari pantangan yang dihitung')
    return n


SISA = ['Pati', 'Guru', 'Ratu', 'Lara']

def usaha(h: K.Hari, urip_lahir=None) -> Nilai:
    jumlah, n = urip_lahir + h.urip, Nilai()
    s = jumlah % 4
    teks = f'{urip_lahir} + {h.urip} = {jumlah}, sisa bagi 4 jatuh di {SISA[s]}'
    if s == 1: n.dukung.append(teks + ' (sangat baik)')
    elif s == 2: n.dukung.append(teks + ' (baik)'); n.catat.append('Ratu, satu tingkat di bawah Guru')
    else: n.tolak.append((teks + ' (buruk)', 'hb'))
    return n


@dataclass(frozen=True)
class Kegiatan:
    nama: str
    nilai: object
    sumber: tuple
    luput: str
    perlu_lahir: bool = False

KEGIATAN = {
    'menikah': Kegiatan('pawiwahan (menikah)', nikah, ('be', 'hb'), 'Belum dihitung: dauh (jam), Carik Walangati, dan kecocokan weton kedua calon.'),
    'ngaben': Kegiatan('ngaben atau atiwa-tiwa', ngaben, ('je', 'hb', 'be'), 'Belum dihitung: Naga Naut, sejumlah kala lain, dan larangan desa adat setempat.'),
    'usaha': Kegiatan('memulai usaha', usaha, ('hb',), 'Hanya memakai urip kelahiran dan urip hari.', True)}


def cari(kode: str, dari: date, sampai: date, urip_lahir=None):
    """Tanggal yang lolos semua aturan, yang tanpa catatan didahulukan."""
    f, hasil = KEGIATAN[kode].nilai, []
    for t in K.rentang(max(dari, K.AWAL_SASIH), min(sampai, K.AKHIR_SASIH)):
        n = f(K.hari(t), urip_lahir)
        if n.lolos: hasil.append((t, n))
    return sorted(hasil, key=lambda x: (bool(x[1].catat), x[0]))
