import unittest
from datetime import date

from haribaik.periksa import kumpulkan_iso, periksa


class BuktiTanggalTest(unittest.TestCase):
    def test_hanya_tanggal_iso_valid_dari_nilai_bersarang(self):
        data = {
            "2028-03-01": "catatan",
            "hasil": [{"tanggal": "2028-02-29"}, ("2028-02-29", "2027-02-29")],
            "lain": [None, {}, "pada 2028-03-02"],
        }
        self.assertEqual(kumpulkan_iso(data), {date(2028, 2, 29)})

    def test_tanggal_kabisat_dalam_beberapa_format(self):
        boleh = {date(2028, 2, 29)}
        for teks in ("29 Februari 2028", "29/02/2028", "2028-02-29", "29 Feb"):
            with self.subTest(teks=teks):
                self.assertEqual(periksa(teks, boleh), [])
        self.assertTrue(periksa("29 Februari 2027", boleh))

    def test_tanggal_tanpa_bukti_dilaporkan_sekali(self):
        boleh = {date(2028, 2, 29)}
        masalah = periksa("29 Februari 2028, 2028-03-01 dan 01/03/2028", boleh)
        self.assertEqual(len(masalah), 1)
        self.assertIn("1 Maret 2028", masalah[0])
