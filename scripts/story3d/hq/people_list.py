"""Who is in the background: our own mixes, nobody real. Shoes 05 and 06 of the
source look like a real brand, so they are never used."""
_h = lambda s, a="young", hi=1: ("macrodetails/height/%s-%s-averagemuscle-averageweight-%sheight" % (s, a, "max" if hi > 0 else "min"), abs(hi))
M, F = dict(sex="male"), dict(sex="female")
PEOPLE = [
    ("m1", dict(M, race="caucasian", extra=[_h("male", hi=.35)]), [("outfit", "male_casualsuit04"), ("shoes", "shoes01"), ("hair", "short02"), ("brow", "eyebrow001")], "skin_young_caucasian_male.jpg"),
    ("m2", dict(M, race="african", muscle="max"), [("outfit", "male_casualsuit03"), ("shoes", "shoes02"), ("hair", "afro01"), ("brow", "eyebrow001")], "skin_young_african_male.jpg"),
    ("m3", dict(M, race="asian", extra=[_h("male", hi=-.25)]), [("outfit", "male_casualsuit06"), ("shoes", "shoes04"), ("hair", "short01"), ("brow", "eyebrow001")], "skin_young_asian_male.jpg"),
    ("m4", dict(M, race="caucasian", age="old"), [("outfit", "male_casualsuit05"), ("shoes", "shoes04"), ("hat", "fedora01"), ("brow", "eyebrow001")], "skin_old_caucasian_male.jpg"),
    ("m5", dict(M, race="african", weight="max"), [("outfit", "male_casualsuit02"), ("shoes", "shoes01"), ("hair", "short04"), ("brow", "eyebrow001")], "skin_middleage_african_male.jpg"),
    ("m6", dict(M, race="caucasian", weight="max", extra=[_h("male", hi=-.2)]), [("outfit", "male_casualsuit01"), ("shoes", "shoes03"), ("hair", "short03"), ("brow", "eyebrow001")], "skin_middleage_caucasian_male.jpg"),
    ("f1", dict(F, race="caucasian", extra=[_h("female", hi=.2)]), [("outfit", "female_casualsuit01"), ("shoes", "shoes02"), ("hair", "ponytail01"), ("brow", "eyebrow003")], "skin_young_caucasian_female.jpg"),
    ("f2", dict(F, race="african"), [("outfit", "female_casualsuit02"), ("shoes", "shoes01"), ("hair", "braid01"), ("brow", "eyebrow003")], "skin_young_african_female.jpg"),
    ("f3", dict(F, race="asian", extra=[_h("female", hi=-.2)]), [("outfit", "female_sportsuit01"), ("shoes", "shoes04"), ("hair", "long01"), ("brow", "eyebrow003")], "skin_young_asian_female.jpg"),
    ("f4", dict(F, race="caucasian", weight="max", age="old"), [("outfit", "female_casualsuit01"), ("shoes", "shoes04"), ("hair", "bob01"), ("brow", "eyebrow003")], "skin_old_caucasian_female.jpg"),
    ("w1", dict(M, race="caucasian", muscle="max"), [("outfit", "male_worksuit01"), ("shoes", "shoes02"), ("hair", "short02"), ("brow", "eyebrow001")], "skin_middleage_caucasian_male.jpg"),
    ("w2", dict(M, race="asian", age="young", extra=[_h("male", hi=.2)]), [("outfit", "male_elegantsuit01"), ("shoes", "shoes03"), ("hair", "short01"), ("brow", "eyebrow001")], "skin_middleage_asian_male.jpg"),
]
# Logos painted over: texture → [(box as fractions x0, y0, x1, y1), shift to clean cloth]
CLEAN = {
    "outfit_female_casualsuit01.jpg": [((.69, .13, .88, .33), (-.50, 0))], "outfit_female_casualsuit02.jpg": [((.69, .13, .88, .33), (-.50, 0)), ((.745, .385, .835, .475), (0, .50))], "outfit_female_sportsuit01.jpg": [((.69, .13, .88, .33), (-.50, 0))],
    "outfit_male_casualsuit02.jpg": [((.47, .08, .65, .27), (-.33, 0))], "outfit_male_casualsuit04.jpg": [((.50, .08, .615, .27), (-.33, 0))],
    "outfit_male_casualsuit06.jpg": [((.40, .10, .66, .22), (0, .14)), ((.17, .10, .31, .20), (0, .14))],
}
HIGH = dict(m1=1.82, m2=1.86, m3=1.70, m4=1.74, m5=1.80, m6=1.76, f1=1.70, f2=1.68, f3=1.60, f4=1.63, w1=1.80, w2=1.79)      # metres
