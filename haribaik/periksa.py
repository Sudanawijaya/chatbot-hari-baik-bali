"""Pemeriksa jawaban: setiap tanggal yang ditulis LLM harus berasal dari alat, dan nama harinya harus benar."""
from __future__ import annotations
import re
from datetime import date
from . import kalender as K

_BLN = {b.lower(): i + 1 for i, b in enumerate(K.BULAN)} | {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'agu': 8, 'agt': 8, 'sep': 9, 'okt': 10, 'nov': 11, 'des': 12}
_NAMA = '|'.join(sorted(_BLN, key=len, reverse=True))
_SAMBUNG = r'(?:\s*(?:,|dan|atau|serta|&|sampai|hingga|s\.d\.|-|–)\s*)+'
_TEKS = re.compile(rf"(?:\b({'|'.join(K.HARI)})\s*(?:,|\()?\s*(?:tanggal\s+)?)?((?:\b\d{{1,2}}{_SAMBUNG})*)\b(\d{{1,2}})\s+({_NAMA})\b\.?(?:\s+(\d{{4}})\b)?", re.I)
_ISO = re.compile(r'\b(\d{4})-(\d{2})-(\d{2})\b')
_ANGKA = re.compile(r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b')
_AWALAN = re.compile(rf"\b(\d{{1,2}})\s+({_NAMA})\b(?!\s+\d{{4}}){_SAMBUNG}(?:(?:{'|'.join(K.HARI)}),?\s*)?\d{{1,2}}\s+(?:{_NAMA})\s+(\d{{4}})", re.I)


def ambil_tanggal(teks: str):
    """Daftar (tahun atau None, bulan, hari, nama hari yang tertulis atau None)."""
    teks = re.sub(r'[*_`]', '', teks)
    hasil = [(int(a), int(b), int(c), None) for a, b, c in _ISO.findall(teks)] + [(int(c), int(b), int(a), None) for a, b, c in _ANGKA.findall(teks)]
    tahun_susulan = {(int(a), _BLN[b.lower()]): int(c) for a, b, c in _AWALAN.findall(teks)}   # "8 Januari dan 7 Februari 2027"
    for nama_hari, deret, d, b, y in _TEKS.findall(teks):
        bln = _BLN[b.lower()]; angka = [int(x) for x in re.findall(r'\d+', deret)] + [int(d)]
        thn = int(y) if y else tahun_susulan.get((int(d), bln))
        for x in angka:
            hasil.append((thn, bln, x, nama_hari.capitalize() if nama_hari and len(angka) == 1 else None))
    return hasil


def kumpulkan_iso(o) -> set[date]:
    """Semua tanggal ISO di dalam keluaran alat."""
    if isinstance(o, dict): return set().union(*(kumpulkan_iso(v) for v in o.values())) if o else set()
    if isinstance(o, (list, tuple)): return set().union(*(kumpulkan_iso(v) for v in o)) if o else set()
    if isinstance(o, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', o):
        try: return {date.fromisoformat(o)}
        except ValueError: return set()
    return set()


def periksa(jawaban: str, boleh: set[date]) -> list[str]:
    masalah, bulan_hari = [], {(t.month, t.day) for t in boleh}
    for y, m, d, nama in ambil_tanggal(jawaban):
        try: t = date(y or 2024, m, d)
        except ValueError: masalah.append(f'{d}-{m}-{y} bukan tanggal yang ada'); continue
        if y is None:
            if (m, d) not in bulan_hari: masalah.append(f'{d} {K.BULAN[m - 1]} tidak berasal dari alat')
            elif nama and not any(x.month == m and x.day == d and K.hari(x).hari == nama for x in boleh): masalah.append(f'{d} {K.BULAN[m - 1]} bukan hari {nama}')
            continue
        if t not in boleh: masalah.append(f'{d} {K.BULAN[m - 1]} {y} tidak berasal dari alat')
        elif nama and K.hari(t).hari != nama: masalah.append(f'{d} {K.BULAN[m - 1]} {y} adalah hari {K.hari(t).hari}, bukan {nama}')
    return list(dict.fromkeys(masalah))
