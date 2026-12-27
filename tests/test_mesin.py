"""Tes bagian yang tidak butuh LLM, kunci API, atau pustaka tambahan.

Jalankan dari folder utama repo: python -m unittest discover tests -v
"""
import csv
import sys
import unittest
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

from haribaik import dewasa as D, kalender as K
from haribaik.alat import jalankan
from haribaik.periksa import periksa


def setahun(tahun):
    return list(K.rentang(date(tahun, 1, 1), date(tahun, 12, 31)))


class TesKalender(unittest.TestCase):
    def test_cocok_dengan_kalender_terbit_2027(self):
        """Dua arah: tidak boleh ada tanggal yang terlewat atau berlebih."""
        kunci = defaultdict(set)
        with open(AKAR / 'data' / 'kunci_kalender.csv', encoding='utf-8') as f:
            for b in csv.DictReader(f):
                kunci[b['rahinan']].add(date.fromisoformat(b['tanggal']))
        self.assertEqual(sum(map(len, kunci.values())), 86)
        for nama, tanggal in kunci.items():
            with self.subTest(rahinan=nama):
                self.assertEqual({t for t in setahun(2027) if K.CARI[nama](t)}, tanggal)

    def test_galungan_berulang_setiap_210_hari(self):
        g = [t for t in K.rentang(date(2026, 1, 1), date(2030, 12, 31)) if 'Galungan' in K.rahinan(t)]
        self.assertTrue(all(b - a == timedelta(210) for a, b in zip(g, g[1:])))
        self.assertTrue(all(K.hari(t).weton == 'Buda Kliwon' and K.hari(t).nama_wuku == 'Dungulan' for t in g))

    def test_nyepi_sekali_setahun(self):
        for tahun in range(2005, 2060):
            with self.subTest(tahun=tahun):
                self.assertEqual(sum('Nyepi' in K.rahinan(t) for t in setahun(tahun)), 1)

    def test_purnama_di_luar_rentang_ditolak(self):
        self.assertIn('galat', jalankan('cari_rahinan', {'nama': 'Purnama', 'dari': '1850-05-01', 'sampai': '1850-05-31'}))


class TesDewasa(unittest.TestCase):
    def test_tanggal_menikah_2027(self):
        lolos = {t for t, _ in D.cari('menikah', date(2027, 1, 1), date(2027, 12, 31))}
        self.assertEqual(lolos, {date(2027, 3, 17), date(2027, 10, 1), date(2027, 10, 13)})

    def test_setiap_penolakan_punya_sumber(self):
        for kegiatan in ('menikah', 'ngaben'):
            for t in setahun(2027):
                for alasan, sumber in D.KEGIATAN[kegiatan].nilai(K.hari(t)).tolak:
                    self.assertIn(sumber, D.SUMBER, alasan)


class TesPemeriksa(unittest.TestCase):
    sah = {t for t in setahun(2027) if K.hari(t).purnama or K.hari(t).tilem}
    format = {
        'lengkap': lambda t: K.tulis(t),
        'tanpa hari': lambda t: f'{t.day} {K.BULAN[t.month - 1]} {t.year}',
        'bulan singkat': lambda t: f'{t.day} {K.BULAN[t.month - 1][:3]} {t.year}',
        'garis miring': lambda t: f'{t:%d/%m/%Y}',
        'iso': lambda t: t.isoformat()}

    def test_tanggal_benar_diloloskan_dan_yang_salah_tertangkap(self):
        for nama, f in self.format.items():
            for t in self.sah:
                with self.subTest(format=nama, tanggal=t):
                    self.assertEqual(periksa(f'Jatuh pada {f(t)}.', self.sah), [])
                    self.assertTrue(periksa(f'Jatuh pada {f(t + timedelta(1))}.', self.sah))

    def test_nama_hari_keliru_tertangkap(self):
        self.assertTrue(periksa('Purnama jatuh pada Kamis, 22 Januari 2027.', self.sah))

    @unittest.expectedFailure
    def test_belum_bisa_tanggal_dengan_kata(self):
        self.assertTrue(periksa('Jatuh pada dua puluh tiga Januari 2027.', self.sah))

    @unittest.expectedFailure
    def test_belum_bisa_pasangan_rahinan_salah(self):
        """22 Januari 2027 adalah purnama, bukan tilem."""
        self.assertTrue(periksa('Tilem jatuh pada Jumat, 22 Januari 2027.', self.sah))


if __name__ == '__main__':
    unittest.main()
