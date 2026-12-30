# SLTC: Sri Lankan Tamil Corpus, Tamil Tokenizer, Spell Checker and Word Completer

[![Dataset on Hugging Face](https://img.shields.io/badge/dataset-Hugging%20Face-yellow)](https://huggingface.co/datasets/Luxshan/sl-tamil-corpus)
[![Paper (PDF)](https://img.shields.io/badge/paper-PDF-b31b1b)](https://luxshan2000.github.io/sri-lankan-tamil-corpus/paper/sltc-paper.pdf)
[![Project page](https://img.shields.io/badge/project-page-blue)](https://luxshan2000.github.io/sri-lankan-tamil-corpus/)
[![Code licence: MIT](https://img.shields.io/badge/code-MIT-green)](LICENSE)
[![tests](https://github.com/Luxshan2000/sri-lankan-tamil-corpus/actions/workflows/tests.yml/badge.svg)](https://github.com/Luxshan2000/sri-lankan-tamil-corpus/actions/workflows/tests.yml)

SLTC (Sri Lankan Tamil Corpus) is a provenance-labelled corpus of written Sri Lankan Tamil. It holds
1,867,935 documents and 295.9 million words from 119 sources in 13 strata: regional, community and
diaspora news, Hansard and other official text, and religious, heritage, academic and literary
writing. Every document records its source, its stratum and what its Sri Lankan label claims. The
corpus comes with a paper that measures how Sri Lankan Tamil is treated in Tamil web data, and with
three tools trained on it: a Tamil tokenizer, a Tamil spell checker and a Tamil word completer.

This repository holds the three tools, a summary of the analysis and the project page. The dataset
itself is on Hugging Face.

![Overview of SLTC: 119 sources are collected and cleaned into SLTC v1.0; the corpus trains a tokenizer, a spell checker and a word completer, and is used with three multilingual web corpora and Indian news to measure a web audit, filter bias, divergence and controls.](images/sltc-overview.png)

<!-- arXiv: add the arXiv link here (and in CITATION.cff) when the preprint is online. -->

- **Dataset:** [huggingface.co/datasets/Luxshan/sl-tamil-corpus](https://huggingface.co/datasets/Luxshan/sl-tamil-corpus) (gated, access approved by hand)
- **Paper:** [SLTC: A Provenance-Labelled Corpus of Sri Lankan Tamil and an Analysis of Variety Bias in Tamil Web Data](https://luxshan2000.github.io/sri-lankan-tamil-corpus/paper/sltc-paper.pdf)
- **Project page:** [luxshan2000.github.io/sri-lankan-tamil-corpus](https://luxshan2000.github.io/sri-lankan-tamil-corpus/) (English and [Tamil](https://luxshan2000.github.io/sri-lankan-tamil-corpus/ta/))
- **Analysis in brief:** [ANALYSIS.md](ANALYSIS.md)

## Key numbers

| | SLTC v1.0 |
|---|---|
| Documents | 1,867,935 |
| Words | 295.9 million |
| Sources | 119 |
| Strata | 13 (6 news strata, official text, 6 smaller strata) |
| Share of words in the news strata | 87% |
| Share of words labelled *variety* (Sri Lankan Tamil writing) | 57% |
| Snapshot | 7 December 2026 |

## Get the dataset

SLTC is on Hugging Face as
[`Luxshan/sl-tamil-corpus`](https://huggingface.co/datasets/Luxshan/sl-tamil-corpus). The dataset
is gated, and every access request is reviewed by hand.

1. Sign in to Hugging Face and open the dataset page.
2. Fill in the access form: name, affiliation, country, intended use and a short description of
   your project.
3. Accept the [SLTC Research Access Terms v1.0](https://huggingface.co/datasets/Luxshan/sl-tamil-corpus/blob/main/LICENSE.md):
   non-commercial research or education only, no redistribution of the text, deletion of items
   removed on a takedown notice, citation of the paper, no attempt to identify or profile people
   named in the corpus, and lawful use in your own country.
4. Wait for review. This can take several days, and a request may be declined, for example when
   the intended use is commercial or unclear.

Once your request is approved:

```python
from datasets import load_dataset

ds = load_dataset("Luxshan/sl-tamil-corpus", split="train")    # log in first: hf auth login
variety = ds.filter(lambda d: d["label_type"] == "variety")   # documents with evidence of Sri Lankan writing
```

When you make training or test splits, split by `source_id` (outlet), so that one outlet does not
appear on both sides.

## Findings in brief

- **Present but unlabelled.** Sri Lankan and diaspora sites supply 9–12% of the Tamil words in
  FineWeb2, HPLT v2 and GlotCC, close to Sri Lanka's share of Tamil speakers, but none of these
  corpora labels this text. Without the sites whose base the authors could not confirm, the share
  is 5.6–8.0%.
- **Filtered first.** Quality filters based on reference language models, which we re-implemented with
  4-gram reference models, remove Sri Lankan news 3.0–5.6 times as often as Indian news.
- **Modest globally, near-categorical locally.** Over all words, Sri Lankan and Indian news differ
  modestly (1.1–1.9 times the within-country divergence, depending on sample size). For most words for shared things, such as
  *police* (பொலிஸ் / போலீஸ்), *hospital* (வைத்தியசாலை / மருத்துவமனை) and *school*
  (பாடசாலை / பள்ளி), and for four families of conventions, the two countries' outlets almost never
  agree.
- **More than a word list.** A classifier tested on unseen outlets still separates the varieties
  after names, institutions and these words are masked (macro-F1 0.97). Scores this close to 1 may
  partly reflect topic and source format.

Tables, figures and caveats are in [ANALYSIS.md](ANALYSIS.md).

## Tools

The three tools are one Python package, `sltc-tools`, in [`tools/`](tools). Each is one Tamil tool
with no variety switch: it learns from Sri Lankan text, accepts Indian spellings, and was tested on
outlets of both countries that it never saw. The v1.0 models are included (about 80 MB), so the
tools work offline. They run on a CPU and need Python 3.11 or newer.

### Install

```bash
pip install "git+https://github.com/Luxshan2000/sri-lankan-tamil-corpus.git#subdirectory=tools"
```

Or from a clone of this repository:

```bash
git clone https://github.com/Luxshan2000/sri-lankan-tamil-corpus.git
cd sri-lankan-tamil-corpus
pip install ./tools
```

### Tamil tokenizer

A SentencePiece unigram tokenizer with 48,000 pieces and byte fallback (`sltc_ta_48k`). It never
splits inside an akshara (a consonant with its vowel sign) and applies Unicode NFC itself.

```python
from sltc_tools.tokenizer import load

tok = load()
tok.tokenize("பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்.")
# ['▁பொலிஸார்', '▁வைத்தியசாலைக்கு', 'ச்', '▁சென்றனர்', '.']
ids = tok.encode("பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்.", add_bos=True, add_eos=True)
# [2, 420, 1445, 349, 3329, 327, 3]
tok.decode(ids)
# 'பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்.'
```

Ids 0–4 are `<pad>`, `<unk>`, `<s>`, `</s>` and `<mask>`; ids 5–68 are reserved control tokens.
`tok.sp` is the underlying `SentencePieceProcessor`, and the model file is
`tools/sltc_tools/models/tokenizer/sltc_ta_48k.model`.

### Tamil spell checker

Repair rules for encoding errors, a word list built from SLTC and a word-bigram language model. It
is built for precision: it flags a word only when it is confident. It is built not to flag Sri Lankan
forms, and it accepts Indian spellings.

```python
from sltc_tools.spell import check

check("பாடசாளையில் மாணவர்கள் கல்வி கற்கின்றனர்.")
# [((0, 11), 'பாடசாளையில்', ['பாடசாலையில்'], 'spelling')]
check("பொலிஸார் வைத்தியசாலைக்கு சென்றனா்.")
# [((25, 33), 'சென்றனா்', ['சென்றனர்'], 'encoding')]
```

Each result is `((start, end), word, suggestions, kind)`. The span refers to the input text, and
`kind` is `spelling` or `encoding` (residue of font conversion, repaired by exact rules). The first
call loads the word list, which takes about a second and 1 GB of memory. The repair rules alone are
available as `from sltc_tools.repair import repair`.

### Tamil word completer

A word-trigram model (about 28 MB) that suggests completions of the word being typed, or the next
word after a space.

```python
from sltc_tools.complete import Completer

c = Completer.load()
c.complete("யாழ்ப்பாணம் மாவட்ட செய")   # the cursor is inside a word
# ['செயலகத்தில்', 'செயலக', 'செயலகத்திற்கு']
c.complete("ஜனாதிபதி ரணில் ")           # the cursor follows a space
# ['விக்ரமசிங்க', 'விக்கிரமசிங்க', 'விக்ரமசிங்கவின்']
```

`c.complete(text, k=5)` returns five suggestions.

### Command line

```bash
sltc-tools tokenize "பொலிஸார் வைத்தியசாலைக்குச் சென்றனர்."
sltc-tools spell "பாடசாளையில் மாணவர்கள் கல்வி கற்கின்றனர்."
sltc-tools complete "யாழ்ப்பாணம் மாவட்ட செய"
```

Without a text argument, each command reads one text per line from standard input.

### Results

On held-out Sri Lankan (SL) and Indian (IN) outlets (paper, Section 7 and Appendix H):

| Tool and measure | System | SL | IN |
|---|---|---:|---:|
| Tokenizer: tokens per word (lower is better) | **SLTC 48k** | **1.72** | 1.63 |
| | Agaram (64k) | 1.77 | **1.56** |
| | IndicBERT v2 | 1.81 | 1.58 |
| | Llama-3.1 | 12.98 | 12.06 |
| Spell checker: correction F0.5 (higher is better) | **SLTC** | **0.80** | **0.84** |
| | Frequency dictionary | 0.59 | 0.62 |
| Word completer: keystrokes saved, % (higher is better) | **SLTC (28 MB)** | **51.9** | 42.2 |
| | Frequency list | 40.8 | 35.0 |
| | Indian-trained | 31.7 | **44.8** |

Tokenizer values are means over outlet groups. Completer values are for news, with three
suggestions. Our tools are trained on SLTC. The spell checker's word list also counts word forms
from Indian text, so that it accepts Indian spellings.

- The tokenizer needs fewer tokens per word on Sri Lankan text than all 15 reference tokenizers,
  which split inside an akshara at 3.8–47.6% of their boundaries. On Indian news, two tokenizers
  trained on Indian text are 3–4% shorter, and on a smaller held-out Sri Lankan set the tokenizer
  and Agaram do not differ, so the gain is small.
- The spell checker leaves 93.8% of correct sentences unchanged, and its first suggestion is right
  in 98% of the errors it flags. It misses 31% of errors, corrects only about half of the errors
  that produce another real word, and is weaker than the dictionary on ல/ள/ழ confusions.
- The word completer saves 51.9% of keystrokes on Sri Lankan news, but 38.3% on other Sri Lankan
  text.

## Limitations

- SLTC is written text, and 81% of its words are news. It is not a balanced sample of Sri Lankan
  Tamil writing, and colloquial writing, literature and speech are outside the paper's claims.
- The spell checker's test errors are synthetic and were not validated by native speakers.
- The tools were compared only with simple baselines and reference tokenizers, not with other
  Tamil spell checkers, keyboards or large language models. No person typed with the completer;
  its evaluation simulates a user.
- The concept pairs, convention features and site labels used in the analysis were compiled with
  model assistance. The authors, who are native speakers of Sri Lankan Tamil, checked the
  lists and labels after the analysis. No independent annotators were used.

More limitations are listed in [ANALYSIS.md](ANALYSIS.md#limitations) and in the paper.

## தமிழில்

SLTC என்பது இலங்கைத் தமிழ் எழுத்து மொழிக்கான ஒரு பெரிய உரைத் தொகுப்பு.

இதில் 119 மூலங்களிலிருந்து பெறப்பட்ட 18.7 இலட்சம் ஆவணங்களும் 29.6 கோடி சொற்களும் உள்ளன. ஒவ்வொரு ஆவணமும் எங்கிருந்து பெறப்பட்டது என்பது பதிவு செய்யப்பட்டுள்ளது. செய்திகள், பாராளுமன்ற மற்றும் அரச ஆவணங்கள், சமய, கல்வி, இலக்கிய எழுத்துகள் இதில் அடங்கும்.

இத்தொகுப்பைக் கொண்டு மூன்று கருவிகள் உருவாக்கப்பட்டுள்ளன: எழுத்துப்பிழை திருத்தி, சொல் நிரப்பி, சொற்கூறாக்கி (tokenizer). இவை பொலிஸ், வைத்தியசாலை, பாடசாலை, திகதி போன்ற இலங்கைத் தமிழ்ச் சொற்களைப் பிழையாகக் கருதுவதில்லை.

## Citation

If you use the corpus, the findings or the tools, please cite the paper:

```bibtex
@misc{thavarasa2026sltc,
  title         = {{SLTC: A Provenance-Labelled Corpus of Sri Lankan Tamil and an Analysis of Variety Bias in Tamil Web Data}},
  author        = {Luxshan Thavarasa and Krishnakumar Lainitha and Sivasuthan Sukumar and Piratheepan Mathivathanan and Jubeerathan Thevakumar},
  year          = {2026},
  howpublished  = {\url{https://huggingface.co/datasets/Luxshan/sl-tamil-corpus}}
}
```

GitHub also reads [CITATION.cff](CITATION.cff) ("Cite this repository").

## Licence

- **Code** (`tools/sltc_tools`, tests): [MIT](LICENSE).
- **Model files** (`tools/sltc_tools/models`): derived from SLTC; non-commercial research and
  education only. See [tools/NOTICE.md](tools/NOTICE.md).
- **Dataset**: [SLTC Research Access Terms v1.0](https://huggingface.co/datasets/Luxshan/sl-tamil-corpus/blob/main/LICENSE.md)
  on Hugging Face. Open-tier items keep their own licences.

To report a problem or ask a question, please open an
[issue](https://github.com/Luxshan2000/sri-lankan-tamil-corpus/issues). To ask for removal of an item,
or for anything that concerns personal data, write to the first author at the e-mail address on the first
page of the paper. Use a public issue only if the request contains nothing private.

## Authors

- Luxshan Thavarasa, Independent Researcher
- Krishnakumar Lainitha, Independent Researcher
- Sivasuthan Sukumar, Department of Computer Science and Engineering, University of Moratuwa, Sri Lanka
- Piratheepan Mathivathanan, Department of Electrical and Electronic Engineering, University of Peradeniya, Sri Lanka
- Jubeerathan Thevakumar, Department of Computer Science and Engineering and Department of Information Technology, University of Moratuwa, Sri Lanka
