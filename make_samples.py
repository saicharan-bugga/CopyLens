"""Creates the demo submissions in the samples/ folder:  python make_samples.py"""
from pathlib import Path

OUT = Path(__file__).parent / "samples"
QUESTION = "Explain the water cycle and describe why it is important for life on Earth."

ORIGINAL = """The water cycle is the continuous movement of water between the oceans, the air and the land. Heat from the sun warms the surface of seas and lakes, turning liquid water into vapour. This vapour rises, cools at height and condenses into tiny droplets that gather as clouds. When the droplets grow too heavy they fall as rain or snow. Some of that water soaks into the soil and refills underground stores, while the rest runs into rivers and returns to the sea. Without this cycle, farms would dry up and people would have no fresh water to drink."""

# Copied with small edits: a new opening and a few changed words.
EDITED = """In this assignment I will write about nature. The water cycle is the continuous movement of water between the oceans, the air and the land. Heat from the sun warms the surface of seas and lakes, turning liquid water into vapour. This vapour goes up, cools at height and condenses into tiny droplets that gather as clouds. When the droplets grow too heavy they fall as rain or snow. Some of that water soaks into the ground and refills underground stores, while the rest runs into rivers and returns to the sea. So it matters a lot to every living thing."""

# Borrows one section and mixes it with original writing.
PARTIAL = """My grandfather is a farmer, so I have watched the seasons closely since childhood. Every June our whole village waits for the monsoon clouds. Heat from the sun warms the surface of seas and lakes, turning liquid water into vapour. This vapour rises, cools at height and condenses into tiny droplets that gather as clouds. For our family that process decides whether the paddy survives. A late monsoon means borrowing money, selling cattle and digging the well deeper than the year before."""

INDEPENDENT_1 = """Think of a single drop of water and follow its journey. It might begin in a puddle outside a school, disappear on a hot afternoon and travel hundreds of kilometres as invisible gas. Plants also add moisture to the atmosphere through their leaves, a process called transpiration. Eventually mountains force the damp air upward, where it chills and releases its load. Glaciers can lock the drop away for centuries. This endless recycling spreads heat around the planet and keeps ecosystems alive, which is why pollution anywhere can affect people far away."""

INDEPENDENT_2 = """Scientists describe four main stages: evaporation, condensation, precipitation and collection. Each stage depends on temperature. Warm conditions speed up evaporation, whereas cool air cannot hold as much moisture. Cities change the pattern because concrete stops rain from sinking into the earth, so floods become more frequent. Planting trees, harvesting rainwater from rooftops and protecting wetlands help repair the balance. Every living cell needs water, therefore damage to the cycle threatens health, food supply and electricity from dams."""

INDEPENDENT_3 = """Water on our planet is very old. The glass you drink today may contain molecules that dinosaurs once swallowed. Nothing new is really created; nature simply moves the same supply from one place to another. Oceans hold nearly all of it, and only a small fraction is fresh and reachable. That tiny share must serve billions of humans, animals and crops. Understanding where it goes allows engineers to plan reservoirs, forecast droughts and decide how much groundwater can safely be pumped."""


# Rewritten by swapping words every few places, to defeat exact matching.
REWORDED = """The water cycle means the nonstop movement of water among oceans, air and land. Sun heat warms the top of seas and lakes, changing liquid water to vapour. This vapour climbs, cools up high and condenses into small droplets which gather as clouds. When droplets become too heavy they drop as rain or snow. Part of that water sinks into soil and refills underground reserves, while remaining water runs to rivers and returns into sea. Without such a cycle, farms would dry out and people would lack fresh drinking water."""


def disguise(text):
    """Imitate a cheat: a Cyrillic look-alike letter plus an invisible character."""
    return text.replace("water", "wаter").replace("droplets", "drop​lets")


def main():
    OUT.mkdir(exist_ok=True)
    files = {
        "asha.txt": ORIGINAL,
        "bharat.txt": EDITED,
        "charan.txt": PARTIAL,
        "deepa.txt": INDEPENDENT_1,
        "esha.txt": INDEPENDENT_2,
        "farhan.txt": INDEPENDENT_3,
        "gita.txt": disguise(ORIGINAL),
        "harish_short.txt": "Sorry sir, I will submit tomorrow.",
        "indu_empty.txt": "",
        "kiran.txt": REWORDED,
    }
    for name, body in files.items():
        text = f"{QUESTION}\n\n{body}\n" if body else ""
        (OUT / name).write_text(text, encoding="utf-8")
    (OUT / "jay_damaged.pdf").write_bytes(b"this is not really a pdf")
    (OUT.parent / "sample_question.txt").write_text(QUESTION, encoding="utf-8")
    print(f"Wrote {len(files) + 1} sample files to {OUT}")


if __name__ == "__main__":
    main()
