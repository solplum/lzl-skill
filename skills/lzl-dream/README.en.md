<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong>
</p>

<div align="center">

# lzl-dream · Classical Chinese Dream Interpretation

<img src="./assets/hero.jpg" alt="lzl-dream Classical Landscape" width="880" />

**Rooted purely in classical Chinese dream texts and seasonal calendrical philosophy—never mixing Western pop psychology, with every classical citation looked up directly from verified sources.**

</div>

---

## What Makes It Different?

Most AI dream interpreters either give vague fortune-cookie replies or force everything into modern anxiety tropes. `lzl-dream` stays strictly inside classical Chinese dream tradition:

- **Find the source of the dream before judging omens**: Following *Zhouli* and *Huangdi Neijing*, it first distinguishes dreams triggered by physical fatigue, lingering daytime thoughts, or sensory stimuli from symbolic dreams worth interpreting—never using fear-mongering shortcuts.
- **Cross-checked across five classical texts**: Draws from **3,505 cleaned classical passages** spanning *Menglin Xuanjie*, *Duanmeng Mishu*, classical *Zhougong Jiemeng*, *Gujin Tushu Jicheng · Dream Section*, and pre-Qin/Han medical and Daoist treatises. Quotes are retrieved verbatim—never hallucinated.
- **Bridges modern objects to classical imagery**: Dreaming of airplanes, elevators, broken phones, or skyscrapers is transparently mapped through traditional symbolic analogy and phonetic wordplay—while clearly distinguishing classical text from modern extrapolation.
- **Thoughtful follow-up or instant reading**: Gently asks 3–4 quick questions (how the dream ended, how your body felt waking up, time of night) if helpful—or interprets right away if you don't remember the details.

---

## What Using It Looks Like

> **You:** Around 4 a.m. I dreamed a black snake bit me, and then I killed it. Can you interpret it?
>
> **Assistant:**
> 1. Checks the solar term, seasonal element balance, and pre-dawn hour (*pingdan*);
> 2. Pulls side-by-side classical entries for "black snake", "bitten", and "slaying" across *Menglin Xuanjie*, *Duanmeng Mishu*, and *Zhougong Jiemeng*;
> 3. Separates possible physical fatigue signals from the narrative turn ("startled first, then overcoming"), offering grounded, plain-language takeaways without superstition.

---

## Try Saying

- *"Last night I dreamed an old family house wall collapsed, though everyone got out safely—interpret it classically."*
- *"Dreamed near dawn about losing a tooth without bleeding; check what the classical books say along with this week's season."*
- *"Been dreaming repeatedly about missing a high-speed train—am I just exhausted, or is there more to it?"*

> Intended as an exploration of classical Chinese cultural tradition and personal reflection—never a substitute for medical care or real-world judgment.

---

<details>
<summary>Installation &amp; Technical Details (click to expand)</summary>

### Classical Corpus Coverage (3,505 Public Domain / MIT-Cleaned Entries)

- ***Menglin Xuanjie*** (`647`): Preface theory, three divination essays, and 16 dream categories across 7 volumes
- ***Duanmeng Mishu*** (`929`): Nine middle-volume branches preserving layered sub-commentaries
- ***Classical Zhougong Jiemeng*** (`952`): Twenty-seven verified categories with opening verse and variant notes
- ***Gujin Tushu Jicheng · Dream Section*** (`965`): Vols. 144–152 covering imperial compilations, essays, historical dream records, and anecdotes
- ***Pre-Qin & Han Medical / Daoist Classics*** (`12`): *Zhouli*, *Qianfulun*, *Liezi*, *Lingshu*, *Lunheng*, and Daoist dream-aversion texts

### Local Setup & Verification

Zero third-party dependencies (Python 3 standard library only):

```bash
git clone https://github.com/solplum/lzl-dream.git ~/.agents/skills/lzl-dream

mkdir -p ~/.gemini/config/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.gemini/config/skills/lzl-dream
mkdir -p ~/.codex/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.codex/skills/lzl-dream
mkdir -p ~/.claude/skills && ln -sfn ~/.agents/skills/lzl-dream ~/.claude/skills/lzl-dream
```

Verify corpus integrity and unit tests:

```bash
cd ~/.agents/skills/lzl-dream
python3 scripts/dream_query.py stats
python3 scripts/test_dream_query.py -v
```

> Sister projects: [high-confidence-mingli-skill](https://github.com/solplum/high-confidence-mingli-skill) (BaZi / Ziwei / Qizheng Siyu) and [fortune-observatory](https://github.com/solplum/fortune-observatory). Also mirrored inside [solplum/lzl-skill](https://github.com/solplum/lzl-skill).

### License

[MIT License](./LICENSE); upstream classical sources are documented in `references/corpus/manifest.json`.

</details>
