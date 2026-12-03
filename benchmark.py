"""Measure accuracy on test cases where the right answer is known:  python benchmark.py

Each case builds a pair of submissions in a known way (copied, edited, reworded,
or written independently) and checks whether the pair is flagged for review.
"""
import random

from detector.engine import analyze

# Twelve paragraphs written separately on six topics, two per topic.
PARAGRAPHS = [
    "Solar panels turn sunlight into electricity using layers of silicon. When light strikes the surface, electrons begin to move and create a current. An inverter then changes this current so that household appliances can use it. Many villages now rely on rooftop systems because power lines are expensive to build. The main drawback is that output falls on cloudy days and stops at night, so batteries are often needed.",
    "My uncle installed panels on his shop last summer and the change was surprising. His monthly bill dropped sharply, although the installation cost took most of his savings. A technician visits twice a year to wash away dust that blocks the light. He believes the investment will pay for itself within five years. Neighbours who laughed at first have started asking him for the contractor's phone number.",
    "A balanced diet supplies the body with energy, repair material and protection against disease. Grains give fuel, pulses and eggs provide protein, while fruit and vegetables add vitamins. Skipping breakfast usually leaves students tired and distracted during morning lessons. Drinking enough water matters just as much as choosing food carefully. Doctors warn that frequent fried snacks raise the risk of obesity and heart trouble later in life.",
    "In our hostel the mess committee changed the menu after many complaints. Students had been buying packets of chips because dinner often tasted dull. The new plan adds sprouts twice a week and replaces sugary drinks with buttermilk. Attendance at dinner improved quickly, and less food ends up in the bins. I learned that people eat sensibly when the healthy option is also pleasant and affordable.",
    "Public libraries offer far more than shelves of books. Readers can borrow novels, study in a quiet hall and use computers without paying anything. Librarians help beginners search for reliable information and avoid misleading websites. Weekend story sessions attract young children and encourage parents to read with them. When a town funds its library properly, people from poorer homes gain the same chance to learn as everyone else.",
    "I first entered the district library to escape a heavy afternoon shower. The smell of old paper and the slow ceiling fans made me stay for hours. An elderly clerk noticed my interest in maps and pulled out an atlas printed before independence. Since then I have visited every Saturday with a notebook. No search engine has ever surprised me the way a misplaced book on a dusty shelf can.",
    "Road accidents remain a leading cause of death among young adults. Speeding, using a phone and riding without a helmet are the most common mistakes. Better lighting, clear markings and speed breakers near schools reduce collisions noticeably. Strict fines change behaviour only when police apply them fairly and regularly. Training programmes should teach new drivers to judge distance and remain patient in heavy traffic.",
    "The junction outside our college has no signal, so crossing it feels like gambling. Buses stop wherever passengers wave, auto drivers reverse without looking and cattle rest on the divider. Last month a classmate fractured an arm while avoiding a speeding van. We collected signatures and submitted a letter to the municipal office. An officer promised a survey, but we are still waiting for anyone to arrive.",
    "Online banking allows customers to transfer money, pay bills and check statements from home. Encryption protects the data while it travels across the network. Fraudsters usually attack people instead of machines, sending messages that pretend to come from the bank. Nobody should ever share a one time password with a caller. Updating the phone and choosing a long secret phrase make an account much harder to break into.",
    "My grandmother refused to touch digital payments until the pandemic closed the nearby branch. I spent three evenings teaching her which button opens the camera and why the amount must be read twice. Now she pays the milk seller by scanning a printed square and enjoys the little confirmation sound. She still writes every transaction in a ruled diary, saying that screens can forget but ink will not.",
    "Forests regulate rainfall, store carbon and shelter an enormous variety of animals. Cutting trees without replanting loosens the soil, which then washes into rivers and raises their beds. Tribal communities often protect these areas because their food and medicine come from them. Satellite images help officials notice illegal clearing quickly. Restoration works best when local species are planted instead of fast growing foreign ones.",
    "We joined a planting drive on a bare hill behind the quarry. Volunteers dug pits in the hard red earth while children carried saplings in cement bags. The organiser insisted that planting was the easy part and that watering through April would decide everything. A year later about half of the neem and tamarind were alive. Goats had eaten many of the others, so this season we are building thorn fences first.",
]

FILLER = ("overall therefore indeed clearly generally basically moreover also truly really "
          "simply often certainly perhaps").split()

# Synonyms a student might swap in to disguise copying.
SYNONYMS = {
    "turn": "convert", "using": "through", "begin": "start", "create": "produce", "use": "utilise",
    "expensive": "costly", "build": "construct", "main": "chief", "drawback": "disadvantage",
    "supplies": "gives", "energy": "power", "provide": "offer", "add": "contribute", "usually": "mostly",
    "tired": "sleepy", "enough": "sufficient", "choosing": "selecting", "carefully": "wisely",
    "offer": "give", "quiet": "silent", "help": "assist", "reliable": "trustworthy", "attract": "draw",
    "encourage": "motivate", "remain": "stay", "common": "frequent", "reduce": "lower",
    "noticeably": "greatly", "regularly": "often", "allows": "lets", "check": "view",
    "protects": "guards", "attack": "target", "share": "reveal", "choosing": "picking",
    "harder": "tougher", "regulate": "control", "enormous": "huge", "shelter": "house",
    "notice": "detect", "quickly": "rapidly", "protect": "defend", "works": "succeeds",
    "student": "pupil", "students": "pupils", "people": "persons", "paying": "spending",
    "falls": "drops", "needed": "required", "frequent": "regular", "raise": "increase",
}


def sentences(text):
    return [s.strip() + "." for s in text.split(".") if s.strip()]


def edit_every(text, gap, rng):
    """Replace one word in every `gap` words."""
    words = text.split()
    for i in range(rng.randrange(gap), len(words), gap):
        words[i] = rng.choice(FILLER)
    return " ".join(words)


def swap_synonyms(text):
    def swap(word):
        core = word.strip(".,").lower()
        return word.lower().replace(core, SYNONYMS[core]) if core in SYNONYMS else word
    return " ".join(swap(w) for w in text.split())


def change_endings(text):
    """Change tense and number: warms -> warming, panels -> panel."""
    result = []
    for i, word in enumerate(text.split()):
        core = word.rstrip(".,")
        tail = word[len(core):]
        if i % 3 == 0 and len(core) > 4:
            core = core[:-1] if core.endswith("s") else core + "s"
        result.append(core + tail)
    return " ".join(result)


def disguise(text):
    return text.replace("a", "а", 12).replace("th", "t​h", 8)


def cases(rng):
    """Yield (kind, should_be_flagged, text_a, text_b)."""
    total = len(PARAGRAPHS)
    for i, base in enumerate(PARAGRAPHS):
        other = PARAGRAPHS[(i + 5) % total]
        mixed = sentences(base)
        rng.shuffle(mixed)
        half = " ".join(sentences(base)[:3] + sentences(other)[:3])
        yield "Exact copy", True, base, base
        yield "Sentences reordered", True, base, " ".join(mixed)
        yield "Half copied", True, base, half
        yield "One word in 8 changed", True, base, edit_every(base, 8, rng)
        yield "One word in 4 changed", True, base, edit_every(base, 4, rng)
        yield "Synonyms swapped", True, base, swap_synonyms(base)
        yield "Word endings changed", True, base, change_endings(base)
        yield "Look-alike letters", True, base, disguise(base)
    for i in range(total):
        for j in range(i + 1, total):
            kind = "Independent, same topic" if i // 2 == j // 2 else "Independent, other topic"
            yield kind, False, PARAGRAPHS[i], PARAGRAPHS[j]


def run(seed=7):
    """Return {kind: (correct, total, should_be_flagged)}."""
    results = {}
    for kind, expected, a, b in cases(random.Random(seed)):
        pair = analyze([("a", a), ("b", b)])["pairs"][0]
        flagged = pair["level"] in ("High", "Medium")
        correct, total, _ = results.get(kind, (0, 0, expected))
        results[kind] = (correct + (flagged == expected), total + 1, expected)
    return results


# Only these cases contain random changes. The others are identical on every run,
# so repeating them would just inflate the counts.
RANDOM_CASES = ("Sentences reordered", "One word in 8 changed", "One word in 4 changed")


def run_many(seeds=range(1, 31)):
    """Repeat the random cases, so one lucky run cannot flatter the result."""
    totals = {}
    for seed in seeds:
        for kind, (correct, total, expected) in run(seed).items():
            if kind in totals and kind not in RANDOM_CASES:
                continue
            c, t, _ = totals.get(kind, (0, 0, expected))
            totals[kind] = (c + correct, t + total, expected)
    return totals


def main():
    results = run_many()
    print("Random edit cases are repeated 30 times; fixed cases are counted once.\n")
    print(f"{'Case':28} {'Expected':10} {'Correct':>9}")
    print("-" * 49)
    for kind, (correct, total, expected) in results.items():
        print(f"{kind:28} {'flag' if expected else 'ignore':10} {correct:>4}/{total:<4}")
    rates = [100 * c / t for c, t, expected in results.values() if expected]
    alarms = sum(t - c for c, t, expected in results.values() if not expected)
    independent = sum(t for _, t, expected in results.values() if not expected)
    print(f"Copies caught, averaged over the {len(rates)} copy cases: {sum(rates) / len(rates):.1f}%")
    print(f"False alarms on independent pairs: {alarms} of {independent}")


if __name__ == "__main__":
    main()
