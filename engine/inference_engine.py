"""Mesin inferensi sistem pakar: Forward Chaining + Certainty Factor.

File ini berisi tiga bagian berurutan:
  1. Basis pengetahuan : memuat dan memvalidasi knowledge_base/rules.json
  2. Inferensi         : forward chaining + perhitungan certainty factor
  3. Penjelasan        : mengubah hasil menjadi JSON untuk ditampilkan

Alur inferensi:
  - Fakta awal = gejala pilihan pengguna beserta CF-nya.
  - Tiap putaran, aturan "menembak" bila SEMUA kondisinya sudah diketahui.
  - CF aturan   = min(CF kondisi) x CF pakar
  - Gabung aturan berkesimpulan sama: CF = lama + baru x (1 - lama)
  - Ulangi sampai tidak ada fakta yang berubah.
"""
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

KB_PATH = Path(__file__).resolve().parent.parent / "knowledge_base" / "rules.json"
URGENCY_TEXT = {"stop": "Hentikan pemakaian", "soon": "Segera periksa", "routine": "Perawatan rutin"}
MAX_ROUNDS = 10  # pengaman; KB yang valid hanya butuh 2-3 putaran


class KnowledgeBaseError(Exception):
    """Basis pengetahuan tidak valid (ID ganda, referensi hilang, dll)."""


class InvalidInputError(ValueError):
    """Input pengguna tidak valid (gejala tidak dikenal atau CF di luar 0-1)."""


# ---------------------------------------------------------------- 1. Basis pengetahuan

@dataclass(frozen=True)
class Rule:
    id: str
    conditions: tuple  # ID gejala / fakta turunan yang harus terpenuhi (AND)
    conclusion: str    # ID fakta turunan atau kerusakan
    cf: float          # Certainty Factor dari pakar (0 < cf <= 1)


@dataclass(frozen=True)
class KnowledgeBase:
    symptoms: dict       # id -> {"id", "category", "text"}
    intermediates: dict  # id -> {"id", "text"}
    damages: dict        # id -> {"id", "name", "solution", "urgency"}
    rules: tuple
    levels: tuple        # pilihan keyakinan pengguna: [{"label", "value"}]
    references: tuple
    disclaimer: str

    def label(self, fact_id):
        """Nama yang mudah dibaca untuk gejala, fakta turunan, atau kerusakan."""
        for group, key in ((self.symptoms, "text"), (self.intermediates, "text"), (self.damages, "name")):
            if fact_id in group:
                return group[fact_id][key]


def load_knowledge_base(path=KB_PATH):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    symptoms = _index(raw["symptoms"])
    intermediates = _index(raw["intermediate_facts"])
    damages = _index(raw["damages"])

    all_ids = list(symptoms) + list(intermediates) + list(damages)
    if len(all_ids) != len(set(all_ids)):
        raise KnowledgeBaseError("Ada ID gejala/fakta/kerusakan yang dipakai lebih dari sekali")
    for damage in damages.values():
        if damage["urgency"] not in URGENCY_TEXT:
            raise KnowledgeBaseError(f"{damage['id']}: urgency tidak dikenal: {damage['urgency']}")

    rules = tuple(_build_rule(r, symptoms, intermediates, damages) for r in raw["rules"])
    _check_rules(rules, symptoms, intermediates)

    return KnowledgeBase(symptoms, intermediates, damages, rules,
                         tuple(raw["certainty_levels"]), tuple(raw["references"]), raw["disclaimer"])


def _index(items):
    indexed = {}
    for item in items:
        if item["id"] in indexed:
            raise KnowledgeBaseError(f"ID ganda: {item['id']}")
        indexed[item["id"]] = item
    return indexed


def _build_rule(raw_rule, symptoms, intermediates, damages):
    rule_id, cf = raw_rule["id"], raw_rule["cf"]
    if not 0 < cf <= 1:
        raise KnowledgeBaseError(f"{rule_id}: CF harus di antara 0 dan 1, bukan {cf}")
    if not raw_rule["if"]:
        raise KnowledgeBaseError(f"{rule_id}: bagian IF tidak boleh kosong")
    for fact_id in raw_rule["if"]:
        if fact_id not in symptoms and fact_id not in intermediates:
            raise KnowledgeBaseError(f"{rule_id}: kondisi tidak dikenal: {fact_id}")
    if raw_rule["then"] not in intermediates and raw_rule["then"] not in damages:
        raise KnowledgeBaseError(f"{rule_id}: kesimpulan tidak dikenal: {raw_rule['then']}")
    return Rule(rule_id, tuple(raw_rule["if"]), raw_rule["then"], cf)


def _check_rules(rules, symptoms, intermediates):
    seen_ids, seen_signatures = set(), set()
    for rule in rules:
        if rule.id in seen_ids:
            raise KnowledgeBaseError(f"ID aturan ganda: {rule.id}")
        seen_ids.add(rule.id)

        # Kondisi dan kesimpulan sama persis = aturan duplikat
        signature = (frozenset(rule.conditions), rule.conclusion)
        if signature in seen_signatures:
            raise KnowledgeBaseError(f"{rule.id}: duplikat dengan aturan lain")
        seen_signatures.add(signature)

        # Fakta turunan hanya boleh dibentuk dari gejala -> tidak mungkin ada perulangan
        if rule.conclusion in intermediates and any(c not in symptoms for c in rule.conditions):
            raise KnowledgeBaseError(f"{rule.id}: fakta turunan hanya boleh berasal dari gejala")


# ---------------------------------------------------------------- 2. Inferensi

@dataclass
class FiredRule:
    rule_id: str
    conditions: list    # [{"id", "text", "cf"}]
    min_cf: float       # CF terkecil di antara kondisi
    expert_cf: float    # CF dari pakar
    result_cf: float    # min_cf x expert_cf
    conclusion: str
    round: int          # putaran pertama aturan ini menembak


@dataclass
class DamageResult:
    damage_id: str
    name: str
    solution: str
    urgency: str        # stop / soon / routine
    cf: float
    rules: list = field(default_factory=list)  # FiredRule pendukung


@dataclass
class DiagnosisResult:
    damages: list       # DamageResult, urut dari CF tertinggi
    derived_facts: dict # fakta turunan {id: cf}
    rounds: int         # jumlah putaran sampai stabil


def combine_cf(old_cf, new_cf):
    """Gabungkan dua CF paralel untuk kesimpulan yang sama."""
    return old_cf + new_cf * (1 - old_cf)


def validate_answers(kb, answers):
    """Ambil hanya gejala ber-CF > 0. Tolak ID tak dikenal atau CF di luar 0-1."""
    if not isinstance(answers, dict):
        raise InvalidInputError("Input harus berupa pasangan gejala dan nilai keyakinan.")
    facts = {}
    for symptom_id, cf in answers.items():
        if symptom_id not in kb.symptoms:
            raise InvalidInputError(f"Gejala tidak dikenal: {symptom_id}")
        if isinstance(cf, bool) or not isinstance(cf, (int, float)) or not 0 <= cf <= 1:
            raise InvalidInputError(f"Nilai keyakinan {symptom_id} harus angka 0 sampai 1.")
        if cf > 0:
            facts[symptom_id] = float(cf)
    return facts


def diagnose(kb, answers):
    user_facts = validate_answers(kb, answers)
    derived, fired = {}, []
    first_round = {}  # rule_id -> putaran pertama menembak
    rounds = 0

    for rounds in range(1, MAX_ROUNDS + 1):
        known = {**user_facts, **derived}
        new_derived, fired = _run_one_round(kb, known, first_round, rounds)
        if _same(new_derived, derived):
            break  # tidak ada perubahan -> inferensi selesai
        derived = new_derived

    return DiagnosisResult(
        damages=_collect_damages(kb, derived, fired),
        derived_facts={k: v for k, v in derived.items() if k in kb.intermediates},
        rounds=rounds,
    )


def _run_one_round(kb, known, first_round, round_no):
    """Satu putaran: cek semua aturan terhadap fakta yang diketahui."""
    derived, fired = {}, []
    for rule in kb.rules:
        if not all(cond in known for cond in rule.conditions):
            continue  # ada kondisi belum terpenuhi -> aturan belum menembak
        min_cf = min(known[cond] for cond in rule.conditions)
        result_cf = min_cf * rule.cf
        first_round.setdefault(rule.id, round_no)

        derived[rule.conclusion] = combine_cf(derived.get(rule.conclusion, 0.0), result_cf)
        fired.append(FiredRule(
            rule_id=rule.id,
            conditions=[{"id": c, "text": kb.label(c), "cf": known[c]} for c in rule.conditions],
            min_cf=min_cf, expert_cf=rule.cf, result_cf=result_cf,
            conclusion=rule.conclusion, round=first_round[rule.id],
        ))
    return derived, fired


def _same(a, b):
    return a.keys() == b.keys() and all(abs(a[k] - b[k]) < 1e-9 for k in a)


def _collect_damages(kb, derived, fired):
    results = []
    for damage_id, cf in derived.items():
        if damage_id not in kb.damages:
            continue
        info = kb.damages[damage_id]
        supporting = [f for f in fired if f.conclusion == damage_id]
        results.append(DamageResult(damage_id, info["name"], info["solution"], info["urgency"], cf, supporting))
    return sorted(results, key=lambda d: d.cf, reverse=True)


# ---------------------------------------------------------------- 3. Penjelasan

def confidence_label(cf):
    """Terjemahkan angka CF menjadi kata supaya mudah dipahami pengguna awam."""
    if cf >= 0.7:
        return "Keyakinan tinggi"
    if cf >= 0.4:
        return "Keyakinan sedang"
    return "Keyakinan rendah"


def result_to_dict(result):
    """Hasil inferensi dalam bentuk JSON: kesimpulan, urgensi, dan aturan yang aktif."""
    damages = []
    for damage in result.damages:
        item = asdict(damage)
        item["confidence_label"] = confidence_label(damage.cf)
        item["urgency_text"] = URGENCY_TEXT[damage.urgency]
        damages.append(item)
    return {"damages": damages, "derived_facts": result.derived_facts, "rounds": result.rounds}
