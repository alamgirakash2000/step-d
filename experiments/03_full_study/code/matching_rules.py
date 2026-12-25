"""Step 4, the matching rules: drug name, then dose form, then strength.

This is the version of the matching test with the errors corrected that its report names. See CORRECTIONS below.
It was frozen before any new document of the full study was read. See results/freeze.txt.
"""
import json, re
from collections import defaultdict
from common import RAW

# CORRECTIONS, all written with the 17 documents of the matching test only
# 1. A brand name stands for the routes that RxNorm has for that brand (Verkazia is only an eye drop, Hyftor only a skin gel).
# 2. The rule name can state the form when the product line does not (Acyclovir Topical PA, ORKAMBI GRANULES, LIDOCAINE PATCHES).
# 3. An extended release product is not an inhaled, eye, nose or skin form (budesonide ER). Powder, spray and liquid for inhaling differ.
# 4. One ingredient with two uses is split by use (everolimus, tolvaptan, tadalafil, sildenafil, tacrolimus, leuprolide). See USES.
# 5. Two different long acting esters are two different drugs (testosterone cypionate and enanthate).
# 6. For skin, eye, nose, rectal and vaginal forms another rule is better than a rule group for Part B or D drugs.
# 7. The word "pack" in a rule name says nothing about the form (KISQALI-FEMARA PACK).

SALTS = set("""hydrochloride hcl hydrobromide hbr acetate sodium sod potassium calcium citrate phosphate phosphates sulfate sulf
tartrate maleate mesylate besylate tosylate ditosylate succinate fumarate dihydrate monohydrate hydrate anhydrous malate bromide
chloride dimeglumine tromethamine nitrate pamoate esylate camsylate hemihydrate trihydrate magnesium disodium carbonate gluconate
lactate olamine decanoate enanthate cypionate dipropionate propionate furoate valerate butyrate acet mofetil etexilate medoxomil
disoproxil alafenamide proxetil axetil pivoxil oxalate stearate benzoate salicylate napsylate saccharate aspartate edisylate
dimesylate hyclate bitartrate""".split())
KEEP = {"calcium", "potassium", "sodium", "magnesium"}  # these can be the drug itself
# Word on the insurer side -> (route, shape, release). None means that the word does not say.
FORMS = {}


def form(words, route, shape, release=None):
    for w in words.split():
        FORMS[w] = (route, shape, release)


form("tabs tab tablet tablets", "oral", "tab", "ir")
form("tb24 tb12 tbcr t24a tb24a tbea", "oral", "tab", "er")
form("tbec", "oral", "tab", "dr")
form("tbdp odt disintegrating", "oral", "tab", "odt")
form("tbso tb3d", "oral", "tab", "tfs")
form("chew chewable", "oral", "tab", "chew")
form("caps cap capsule capsules cpsp", "oral", "cap", "ir")
form("cp24 cp12 cpcr cp24a", "oral", "cap", "er")
form("cpdr cpep csdr", "oral", "cap", "dr")
form("subl sublingual", "sublingual", "tab")
form("syrp syrup elix elixir intensol", "oral", "liquid")
form("conc concentrate", "oral", "liquid")
form("susr", "oral", "liquid")
form("lq", "oral", "liquid")
form("soln solution susp suspension", None, "liquid")
form("solr recon", None, "liquid")
form("pack packet packets powd powder pellets cdpk tbpk cppk thpk", None, None)
form("gran granule granules", "oral", "granules")
form("inj injection injectable intravenous subcutaneous intramuscular soaj sopn sosy soct vial vials syringe syringes syrg clickject auto-injector autoinjector "
     "injector piggyback ampul cartridge iv sc im wearable", "injection", None)
form("pen pens penfill kwikpen flexpen pushtouch sureclick", "injection", None)
form("crea cream", "topical", "cream")
form("oint ointment", None, "ointment")
form("gel", None, "gel")
form("lotn lotion", "topical", "lotion")
form("foam", None, "foam")
form("topical external", "topical", None)
form("ptch patch patches pt24 pt72 pttw ptwk", "topical", "patch")
form("transdermal", "topical", None)
form("nebulization inhalation inhaler inha inh", "inhalation", None)
form("nebu nebulizer neb", "inhalation", "liquid")
form("hfa aero aerosol", "inhalation", "spray")
form("aepb podhaler diskus", "inhalation", "powder")
form("ophthalmic drops ophth", "ophthalmic", None)
form("nasal", "nasal", None)
form("supp suppository rectal enem enema", "rectal", None)
form("vaginal", "vaginal", None)
form("film buccal", "buccal", None)
form("oral", "oral", None)
RELEASE = {"er": "er", "xr": "er", "sr": "er", "xl": "er", "cr": "er", "la": "er", "extended": "er", "ext": "er", "dr": "dr",
           "delayed": "dr", "ec": "dr"}
NOISE = set("""and or of for the with in to w kit kits starter start pack pak titration maintenance induction dose doses daily day days
week weekly twice once month months package pf cf rel release hr hour hours x crohns crohn s disease uc hs ps uv psoriasis uveitis
adolescent pediatric peds ped non-aerosol spray pump metered-dose metered single multi use prefilled hs/ps sprinkle dosepak titr tk
new starts only gram gm ml mg mcg unit units free per area device refill final form delivery system wafer ped/ado wt kg up""".split())
NUMBER = r"(\d[\d,]*\.?\d*|\.\d+)"
STRENGTH = re.compile(NUMBER + r"\s*(mg|mcg|gm|gram|grams|g|unit|units|meq|%)(?![a-z])"
                      r"(?:\s*/\s*" + NUMBER + r"?\s*(ml|hr|24hr|hour|24 hour|24 hours|12 hr|actuation|act|day|days|3days|dose|gm|gram|g|week|vial|mg)(?![a-z]))?")
TO_MG = {"mg": 1, "mcg": .001, "gm": 1000, "gram": 1000, "grams": 1000, "g": 1000, "unit": 1, "units": 1, "meq": 1, "%": 1, "unt": 1}
# RxNorm dose form -> (route, shape, release)
RX_FORMS = {
    "Oral Tablet": ("oral", "tab", "ir"), "Extended Release Oral Tablet": ("oral", "tab", "er"),
    "Delayed Release Oral Tablet": ("oral", "tab", "dr"), "Disintegrating Oral Tablet": ("oral", "tab", "odt"),
    "Chewable Tablet": ("oral", "tab", "chew"), "Tablet for Oral Suspension": ("oral", "tab", "tfs"),
    "Oral Capsule": ("oral", "cap", "ir"), "Extended Release Oral Capsule": ("oral", "cap", "er"),
    "Delayed Release Oral Capsule": ("oral", "cap", "dr"), "Sublingual Tablet": ("sublingual", "tab", None),
    "Oral Solution": ("oral", "liquid", "ir"), "Oral Suspension": ("oral", "liquid", "ir"),
    "Transdermal System": ("topical", "patch", None), "Medicated Patch": ("topical", "patch", None),
    "Extended Release Suspension": ("oral", "liquid", "er")}


NOT_ORAL_ER = {"inhalation", "ophthalmic", "nasal", "rectal", "vaginal", "buccal", "sublingual"}
NOT_PART_B = {"topical", "ophthalmic", "nasal", "rectal", "vaginal"}


def rx_form(name):
    if name in RX_FORMS:
        return RX_FORMS[name]
    low = name.lower()
    if low == "pack":
        return (None, None, None)
    for word, route in (("oral", "oral"), ("ophthalmic", "ophthalmic"), ("nasal", "nasal"), ("inhal", "inhalation"),
                        ("rectal", "rectal"), ("vaginal", "vaginal"), ("transdermal", "topical"), ("buccal", "buccal"),
                        ("topical", "topical")):
        if word in low:
            break
    else:
        route = "injection" if re.search(r"inject|syringe|cartridge", low) else None
    shape = next((s for s in ("cream", "ointment", "gel", "lotion", "foam") if s in low), None)
    if shape is None and re.search("solution|suspension", low):
        shape = "liquid"
    if shape is None and route == "inhalation":
        shape = "powder" if "powder" in low else "spray" if "metered" in low or "spray" in low else None
    if shape is None and low.endswith("oral granules"):
        shape = "granules"
    return (route, shape, None)


def words(text):
    text = text.lower().replace("\u2019", "'").replace("'s", "s").replace("'", "")
    text = re.sub(r"\bu-\s*(\d)", r"u\1", text)
    return [w for w in re.split(r"[^a-z0-9.]+", text) if w and w != "."]


def core(tokens):
    """Name words without salts. The salt stays when nothing else is left."""
    left = [t for t in tokens if t not in SALTS]
    return left or [t for t in tokens if t in KEEP] or list(tokens)


# The fluid that a drug is mixed in is not part of the drug name or strength.
FLUID = re.compile(r"(\s+in\s+|\s*-\s*)(\d*\.?\d+\s*%\s*)?(dextrose|sodium chloride|sod chlor|nacl)(\s+\d*\.?\d+\s*%)?(\s*\(iso-osm\))?")
SYNONYMS = {"colistimethate": "colistin"}


ESTERS = {"cypionate", "enanthate", "undecanoate", "decanoate", "valerate", "palmitate"}
# Ingredients whose products have two uses with separate rules. The first pattern that fits gives the use. For the insurer side
# the product line is read first, then the rule name. No pattern means that the use is not known, and nothing is excluded.
USES = {
    "everolimus": [(r"zortress|transplant", "transplant"), (r"antineoplastic|afinitor|torpenz|yulithira|oncolog|cancer", "cancer")],
    "tolvaptan": [(r"polycys|kidney|jynarque|adpkd", "kidney"), (r"hyponatremia|samsca", "low sodium")],
    "tadalafil": [(r"pulm|\bpah\b|adcirca|alyq|tadliq", "lung pressure"), (r"cialis|\bbph\b|prostat", "prostate")],
    "sildenafil": [(r"pulm|\bpah\b|revatio|liqrev", "lung pressure"), (r"viagra", "erection")],
    "tacrolimus": [(r"dermatitis|topical|protopic|ointment|\boint\b", "skin"), (r"transplant|prograf|astagraf|envarsus", "transplant")],
    "leuprolide": [(r"\bped\b|pediatric|puberty|fensolvi", "child")]}


def drug_use(drug):
    """The use of one drug code, from its RxNorm name, form and strength."""
    names, low = {n for _, n in drug.base}, drug.name.lower()
    if "everolimus" in names and drug.strengths:
        return "transplant" if max(v for v, _ in drug.strengths) <= 1 else "cancer"
    if "tolvaptan" in names:
        return "low sodium" if "hyponatremia" in low or "samsca" in low else "kidney"
    if names & {"tadalafil", "sildenafil"} and len(names) == 1:
        return "lung pressure" if re.search(r"pulmonary|adcirca|alyq|tadliq|revatio|liqrev", low) else ""
    if "tacrolimus" in names and drug.forms:
        return "skin" if drug.forms[0][0] == "topical" else "transplant"
    if "leuprolide" in names:
        return "child" if re.search(r"pediatric|fensolvi", low) else "adult"
    return ""


SUFFIX = re.compile(r"\b[a-z]{6,}-([a-z]{4})\b")  # adalimumab-aaty and adalimumab-adbm are different products


def number(text):
    return float(text.replace(",", ""))


def strengths_in(text):
    """Strengths printed by the insurer as (amount in mg, amount of the unit below the line or None, unit below the line)."""
    out = []
    for m in STRENGTH.finditer(text.lower()):
        value = number(m[1]) * TO_MG[m[2]]
        if m[2] == "%":
            out.append((value * 10, 1.0, "ml"))
        elif m[4] and "day" in m[4]:  # patches: amount for each hour
            out.append((value, (number(m[3]) if m[3] else 1.0) * 24, "hr"))
        else:
            out.append((value, (number(m[3]) if m[3] else 1.0) if m[4] else None, m[4]))
    # Combinations such as 25-100 mg, 5-325 mg, 10/20 mg
    for m in re.finditer(r"((?:\d+\.?\d*\s*[-/]\s*)+)(?=\d+\.?\d*\s*mg)", text.lower()):
        out += [(number(x), None, None) for x in re.findall(r"\d+\.?\d*", m[1])]
    return out


class Drug:
    """One drug code with its names, dose form and strength from RxNorm."""

    def __init__(self, code, answer):
        h = answer["rxcuiStatusHistory"]
        a, features = h["attributes"], h.get("definitionalFeatures") or {}
        self.code, self.name, self.kind = code, a["name"], a["tty"]
        brand = re.search(r"\[([^\[\]]+)\]\s*$", self.name)
        self.brand = brand[1] if brand and self.kind in ("SBD", "BPCK") else ""
        self.pack = self.kind in ("BPCK", "GPCK")
        self.form_names = [d["doseFormName"] for d in features.get("doseFormConcept", [])]
        if self.pack:
            inside = " ".join(p.get("packName", "") for p in (h.get("pack") or {}).get("packConcept", [])) or self.name
            self.form_names = [f for f in sorted(RX_FORMS, key=len, reverse=True) if f.lower() in inside.lower()][:1] or self.form_names
        self.forms = [rx_form(f) for f in self.form_names]
        self.forms += [("oral", "granules", None) for f in self.form_names if f == "Granules for Oral Suspension"]
        # Granules in capsules are printed as sprinkle capsules, and some powders for inhaling are printed as capsules.
        self.forms += [("oral", "cap", None) for f in self.form_names if f.endswith("Oral Granules")]
        self.forms += [(route, "cap", None) for f in self.form_names if f == "Inhalation Powder" for route in ("inhalation", "oral")]
        self.ingredients, self.strengths, self.base = [], [], []
        size = re.match(r"([\d.]+) ML ", self.name)
        self.size = float(size[1]) if size else None
        for x in features.get("ingredientAndStrength", []):
            names = {x.get(k) or "" for k in ("baseName", "bossName", "activeIngredientName", "moietyName")} - {""}
            self.ingredients.append([frozenset(core(words(n))) for n in names])
            self.base.append((x.get("baseRxcui"), x.get("baseName") or ""))
            try:
                value, unit = float(x["numeratorValue"]), x["numeratorUnit"].lower()
                below, below_unit = float(x.get("denominatorValue") or 1), (x.get("denominatorUnit") or "").lower()
                value = value * TO_MG.get(unit, 1) / below
                if below_unit == "mg":  # creams and gels are given for each mg, insurers print % or an amount for each gram
                    value, below_unit = value * 1000, "gm"
                # RxNorm uses 1 MG as a filler for some products made from blood, so it is not a strength.
                if not (value == 1 and below_unit == "each" and "Injection" in self.form_names):
                    self.strengths.append((value, below_unit))
            except (KeyError, ValueError, ZeroDivisionError):
                pass
        self.brand_words = tuple(self.clean_brand(self.brand))
        self.use = drug_use(self)
        self.esters = ESTERS & set(words(self.name))

    @staticmethod
    def clean_brand(brand):
        out = []
        for w in words(brand):
            if out and (re.match(r"[\d.]", w) or w in ("day", "pack", "starter", "titration", "dose", "kit", "therapy", "co", "patient",
                                                         "initiation", "induction", "carton")):
                break
            out.append(w)
        return out

    def ingredient_key(self):
        return frozenset(b[0] for b in self.base)


def load_drugs():
    drugs = {}
    with open(RAW / "rxnorm" / "history_status.jsonl", encoding="utf-8") as f:
        for line in f:
            x = json.loads(line)
            if x["answer"].get("rxcuiStatusHistory"):
                drugs[x["rxcui"]] = Drug(x["rxcui"], x["answer"])
    return drugs


class Names:
    """All brand names and ingredient words that RxNorm gives for the drug codes in the plan file."""

    def __init__(self, drugs):
        self.brands, self.brand_ingredients, self.ingredient_words = set(), defaultdict(set), set()
        self.brand_routes = defaultdict(set)
        single = {d.brand_words for d in drugs.values() if d.brand_words and not d.pack}
        for d in drugs.values():
            if d.pack and d.brand_words:  # a pack gets the brand of the drug inside, such as Alunbrig Initiation Pack
                d.brand_words = next((d.brand_words[:n] for n in range(len(d.brand_words), 0, -1) if d.brand_words[:n] in single),
                                     d.brand_words)
            if d.brand_words:
                self.brands.add(d.brand_words)
                self.brand_ingredients[d.brand_words].add(d.ingredient_key())
                self.brand_routes[d.brand_words] |= {route for route, _, _ in d.forms}
            for names in d.ingredients:
                for n in names:
                    self.ingredient_words |= {w for w in n if len(w) > 1}
        self.longest = max(map(len, self.brands))


class Product:
    """One product line of an insurer rule."""

    def __init__(self, text, rule, names, title=None, part_b_group=False):
        self.text, self.rule, self.part_b_group = text, rule, part_b_group
        self.title = Product(title, rule, names) if title else None
        low = FLUID.sub(" ", text.lower())
        self.words = words(low)
        # The longest known brand name at the start of the line.
        self.brand = ()
        for n in range(min(names.longest, len(self.words)), 0, -1):
            if tuple(self.words[:n]) in names.brands:
                self.brand = tuple(self.words[:n])
                break
        rest = self.words[len(self.brand):]
        self.strengths = strengths_in(low)
        self.suffix = set(SUFFIX.findall(low))
        self.routes, self.shapes, self.releases, name = set(), set(), set(), []
        found = [w for w in rest if w in FORMS or w in RELEASE]
        for w in rest:
            if w in RELEASE:
                self.releases.add(RELEASE[w])
            elif w in FORMS:
                route, shape, release = FORMS[w]
                if route:
                    self.routes.add(route)
                if shape:
                    self.shapes.add(shape)
                if release and release != "ir":
                    self.releases.add(release)
                elif release == "ir":
                    self.releases.add("ir")
            elif w not in NOISE and not re.match(r"[\d.]", w):
                name.append(SYNONYMS.get(w, w))
        if len(self.releases) > 1:
            self.releases.discard("ir")
        if "sprinkle" in rest or "cpsp" in rest:
            self.releases.discard("ir")
        if self.routes & {"sublingual", "buccal", "vaginal", "rectal", "nasal", "ophthalmic", "inhalation", "topical"}:
            self.routes.discard("oral")
        self.generic = frozenset(name)
        self.has_form = bool(found)
        self.says_form = bool(self.routes or self.shapes)
        self.esters = ESTERS & set(self.words)
        # The routes that RxNorm has for the brand, used when a brand name stands for a generic drug
        self.brand_routes = names.brand_routes.get(self.brand, set()) if self.brand else set()
        self.ingredient_words = frozenset(core(name)) & names.ingredient_words

    def name_level(self, drug, names):
        """1 same brand or same generic name, 2 other name of the same ingredient, 0 no match."""
        if drug.brand:
            if self.brand and self.brand == drug.brand_words:
                return 1
            if not self.brand and self.same_generic(drug):
                return 2
            return 0
        if not self.brand:
            return 1 if self.same_generic(drug) else 0
        return 2 if drug.ingredient_key() in names.brand_ingredients[self.brand] else 0

    def same_generic(self, drug):
        if not drug.ingredients or not self.generic:
            return False
        suffix = set(SUFFIX.findall(drug.name.lower()))
        if not drug.brand and suffix and self.suffix and not suffix & self.suffix:
            return False
        used = set()
        for options in drug.ingredients:
            hit = [o for o in options if o <= self.generic]
            if not hit:
                return False
            used |= max(hit, key=len)
        return not (self.ingredient_words - used - {w for o in drug.ingredients for n in o for w in n})

    def use(self, ingredient):
        """The use that the product line or the rule name states for an ingredient with two uses."""
        for text in (self.text, self.title.text if self.title else ""):
            for pattern, use in USES[ingredient]:
                if re.search(pattern, text.lower()):
                    return use
        return ""

    def excluded(self, drug):
        """True when something other than the printed form shows that this product is another drug or another form."""
        routes = {route for route, _, _ in drug.forms} - {None}
        if self.releases - {"ir"} and routes and routes <= NOT_ORAL_ER:
            return True
        if self.esters and drug.esters and not self.esters & drug.esters:
            return True
        if not drug.brand and self.brand_routes and None not in self.brand_routes and routes and not routes & self.brand_routes:
            return True
        if not self.says_form and self.title and self.title.says_form and not self.title.route_and_shape_fit(drug):
            return True
        for _, name in drug.base:
            if drug.use and name in USES:
                mine = self.use(name)
                if mine and mine != drug.use:
                    return True
        return False

    def same_use(self, drug):
        return any(drug.use and n in USES and self.use(n) == drug.use for _, n in drug.base)

    def route_and_shape_fit(self, drug):
        for route, shape, _ in drug.forms:
            if (drug.pack and route is None) or not ((self.routes and route and route not in self.routes)
                                                     or (self.shapes and shape and shape not in self.shapes)):
                return True
        return not drug.forms

    def form_fits(self, drug):
        if not self.has_form or not drug.forms:
            return True
        for route, shape, release in drug.forms:
            if drug.pack and route is None:
                return True
            if self.routes and route and route not in self.routes:
                continue
            if self.shapes and shape and shape not in self.shapes:
                continue
            if self.releases and release and release not in self.releases:
                continue
            return True
        return False

    def strength_fits(self, drug):
        """None when there is nothing to compare."""
        if not self.strengths or not drug.strengths or drug.pack:
            return None
        for amount, below, unit in self.strengths:
            for value, rx_unit in drug.strengths:
                options = [value]
                if drug.size:
                    options.append(value * drug.size)
                mine = [amount]
                if below:
                    mine.append(amount / below)
                if any(abs(a - b) <= .03 * b for a in mine for b in options if b):
                    return True
        return False


def match(drug, products, names):
    """Return (rule ids, how, reason, products used) for one drug code against the products of one document."""
    named = [(p.name_level(drug, names), p) for p in products]
    level = 1 if any(n == 1 for n, _ in named) else 2
    named = [p for n, p in named if n == level]
    if not named:
        return [], "", "drug name is not in the document", []
    how = "same name" if level == 1 else "other name of the same ingredient"
    formed = [p for p in named if p.form_fits(drug) and not p.excluded(drug)]
    if not formed:
        return [], how, "drug is in the document, but not in this dose form", named
    fits = [(p.strength_fits(drug), p) for p in formed]
    good = [p for f, p in fits if f is not False]
    if not good:
        return [], how, "drug is in the document, but not in this strength", formed
    if len({p.rule for p in good}) > 1 and drug.forms and drug.forms[0][0] in NOT_PART_B and any(not p.part_b_group for p in good):
        good = [p for p in good if not p.part_b_group]
        fits = [(f, p) for f, p in fits if p in good]
    if len({p.rule for p in good}) > 1 and any(p.same_use(drug) for p in good):
        good = [p for p in good if p.same_use(drug)]
        fits = [(f, p) for f, p in fits if p in good]
    if len({p.rule for p in good}) > 1 and any(f for f, _ in fits):
        good = [p for f, p in fits if f]  # a printed strength that fits is better than no printed strength
    if len({p.rule for p in good}) > 1 and any(p.has_form for p in good):
        good = [p for p in good if p.has_form]
    if len({p.rule for p in good}) > 1:  # rule names such as BEXAROTENE (TOPICAL)
        by_title = [p for p in good if p.title and (p.title.says_form or p.title.releases) and p.title.form_fits(drug)]
        good = [p for p in by_title if p.title.shapes] or by_title or good  # LIDOCAINE PATCHES before TOPICAL LIDOCAINE
    if len({p.rule for p in good}) > 1:  # prefer the product whose words are all in the RxNorm name, such as Kisqali Femara
        known = set(words(drug.name)) | SALTS
        extra = [len([w for w in p.generic if w not in known]) for p in good]
        good = [p for n, p in zip(extra, good) if n == min(extra)]
    rules = sorted({p.rule for p in good})
    return rules, how, "one rule" if len(rules) == 1 else "several rules", good


NO_RULE_B_OR_D = "only in the Part B or D list of the document, which is not a prior authorization rule"


def match_document(drug, products, b_or_d, names):
    """Match against the rules first. The Part B or D list gives the reason when there is no rule."""
    rules, how, reason, used = match(drug, products, names)
    other, _, _, other_used = match(drug, b_or_d, names)
    if other and not rules:
        return [], "", NO_RULE_B_OR_D, []
    if other and rules:
        # Everolimus 0.75 MG is printed with its strength in the Part B or D list, and the cancer rule prints no strength.
        if any(p.strength_fits(drug) for p in other_used) and not any(p.strength_fits(drug) for p in used):
            return [], "", NO_RULE_B_OR_D, []
    return rules, how, reason, used
