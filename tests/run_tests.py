"""Jalankan skenario uji dan cetak tabel Markdown. Dari folder proyek: python -m tests.run_tests"""
import json
import sys
from pathlib import Path

from engine.inference_engine import InvalidInputError, diagnose, load_knowledge_base

CASES_PATH = Path(__file__).resolve().parent / "test_cases.json"
TOLERANCE = 0.001  # selisih CF yang masih dianggap sama


def run_case(kb, case):
    """Kembalikan (ID kerusakan teratas atau None, CF atau None)."""
    result = diagnose(kb, case["input"])
    if not result.damages:
        return None, None
    return result.damages[0].damage_id, result.damages[0].cf


def is_match(case, top_id, top_cf):
    if case["expected_top"] is None:
        return top_id is None
    return top_id == case["expected_top"] and abs(top_cf - case["expected_cf"]) <= TOLERANCE


def check_invalid_inputs(kb):
    """Input tidak valid harus ditolak dengan InvalidInputError, bukan crash."""
    bad_inputs = [{"G99": 1.0}, {"G01": 2}, {"G01": "ya"}, {"G01": -0.5}, "bukan dict"]
    for bad in bad_inputs:
        try:
            diagnose(kb, bad)
        except InvalidInputError:
            continue
        return False
    return True


def main():
    kb = load_knowledge_base()
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))

    print("| ID | Input | Diharapkan | Keluaran | Status |")
    print("|----|-------|------------|----------|--------|")
    passed = 0
    for case in cases:
        top_id, top_cf = run_case(kb, case)
        ok = is_match(case, top_id, top_cf)
        passed += ok

        fmt = lambda i, c: "Tidak ada kesimpulan" if i is None else f"{i} ({c * 100:.1f}%)"
        expected = fmt(case["expected_top"], case["expected_cf"])
        actual = fmt(top_id, top_cf)
        inputs = ", ".join(f"{k}={v}" for k, v in case["input"].items()) or "(kosong)"
        print(f"| {case['id']} | {inputs} | {expected} | {actual} | {'Sesuai' if ok else 'GAGAL'} |")

    invalid_ok = check_invalid_inputs(kb)
    print(f"\nPenolakan input tidak valid: {'OK' if invalid_ok else 'GAGAL'}")
    print(f"Hasil: {passed}/{len(cases)} skenario sesuai")
    return 0 if passed == len(cases) and invalid_ok else 1


if __name__ == "__main__":
    sys.exit(main())
