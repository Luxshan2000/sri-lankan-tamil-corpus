# SLTC analysis in brief

This is a summary of the analysis in the paper
[SLTC: A Provenance-Labelled Corpus of Sri Lankan Tamil and an Analysis of Variety Bias in Tamil Web Data](https://luxshan2000.github.io/sri-lankan-tamil-corpus/paper/sltc-paper.pdf).
All numbers come from the paper and the dataset card. The paper gives the methods, the confidence
intervals and the appendices.

## The question

Tamil is an official language of Sri Lanka and of the Indian state of Tamil Nadu, and both write
it to a shared standard. Its language technology is built mostly from Indian Tamil, and every large
corpus files all Tamil under one language code. The paper calls this the *Indian-Tamil default*.
Indian Tamil is a legitimate standard. The problem is the missing label: without it, Sri Lankan
text is absorbed into "Tamil", and its absence cannot be seen, measured or corrected.

## Contributions

1. **SLTC**: 295.9M words of written Sri Lankan Tamil from 119 sources, with per-document labels
   that separate text *written by Sri Lankans* from text *about Sri Lanka*, a quality audit,
   privacy filtering and rights tiers.
2. **Present but unlabelled**: Sri Lankan and diaspora sites supply 9–12% of the Tamil words in
   three multilingual web corpora, and none labels this text. Quality filters based on reference language
   models, re-implemented with 4-gram reference models, remove Sri Lankan news 3.0–5.6 times as often as Indian news.
3. **Modest globally, near-categorical locally**: word divergence between the countries is 1.1–1.9 times
   the within-country baseline, but most words for shared referents and four families of conventions
   separate the countries' outlets. The signal passes masking controls with decision rules fixed
   in advance (pre-registered).
4. **Three tools** trained on SLTC: a tokenizer, a spell checker and a word completer that treat
   Sri Lankan forms as normal Tamil and run on a laptop.

## How Sri Lankan is Tamil web data?

The audit covers the complete Tamil subsets of FineWeb2 (5.57M documents), HPLT v2 cleaned (6.11M)
and GlotCC v1 (0.35M). It labels the *provenance* of each site, that is, where the site that
published the text is based. It keeps counts only.

| % of Tamil words | FineWeb2 | HPLT v2 | GlotCC |
|---|---:|---:|---:|
| Sri Lankan + diaspora sites | 10.8 | 9.4 | 11.7 |
| 95% interval (over sites) | 8.5–13.5 | 7.7–11.4 | 8.2–16.1 |
| Strict floor | 7.6 | 4.7 | 6.9 |
| `.lk` domains only | 1.8 | 0.9 | 1.5 |
| India-origin sites | 57.3 | 45.7 | 59.5 |
| News / government, % of Sri Lankan documents | 83 / 1.0 | 81 / 0.7 | 77 / 2.0 |

The strict floor counts only `.lk` domains, entries of the SLTC source registry and known outlets.
For reference, Sri Lanka has at most about 7% of Tamil speakers. Sri Lankan web text is therefore
not scarce relative to its speakers. But no corpus labels it, about 80% of it is news, and the
three corpora share few of its URLs. Provenance is also not variety: diaspora networks publish
Indian entertainment copy, and Sri Lankan outlets carry wire and translated copy. Site labels were
compiled with model assistance. The authors, who are native speakers of Sri Lankan Tamil, checked
339 of them after the analysis. Of the 260 checked sites labelled Sri Lankan or diaspora, they
confirmed 99, moved 4 to Indian and could not confirm where 157 are run, mostly because the sites
are offline. Without these sites the share is 5.6–8.0% instead of 9–12%.

## Quality filters remove Sri Lankan news first

![A perplexity filter trained on Tamil Wikipedia removes more Sri Lankan news than Indian news at every cut-off; at a 10% cut it removes 16.6% of Sri Lankan news and 3.4% of Indian news.](images/quality-filter-bias.png)

Tamil data pipelines drop "low-quality" text with a language model of a reference corpus, or with
per-language heuristics. The paper re-implements both on SLTC news (108,150 documents) and on
Indian news crawled under the same policy (22,670 documents), with equal weight per country.

- A perplexity filter trained on Tamil Wikipedia removes more Sri Lankan than Indian news at every
  cut-off.
- A filter that drops 10% of a balanced pool removes 16.6% of Sri Lankan news and 3.4% of Indian
  news: a ratio of 4.8 [3.2, 8.3], or 5.6 when document length is matched.
- At the CCNet, CulturaX and Sangraha cut-offs, the ratio is 3.0–5.6.
- FineWeb2's Tamil stop-word rule, whose list includes இந்திய ("Indian"), rejects 24% of Sri
  Lankan and 5% of Indian documents.

The removed Sri Lankan items that were sampled were ordinary news reports.

## Modest globally, near-categorical locally

![Three panels comparing news outlet groups: (a) character 3-gram divergence, where cross-country pairs diverge only modestly more; (b) divergence in the choice between Sri Lankan and Indian forms of the same concepts, with two near-categorical blocks; (c) share of the Sri Lankan form per concept for Sri Lankan and Indian outlet groups.](images/sri-lankan-vs-indian-tamil-divergence.png)

The comparison uses matched, entity-masked news from 41 Sri Lankan and 38 Indian outlet groups
(outlets merged by owner).

**Modest globally.** Over all words, Sri Lankan–Indian divergence is 1.28 [1.24, 1.33] times the
Indian–Indian divergence (word Jensen–Shannon divergence). The factor is 1.60 for character
3-grams and 1.30 for the out-of-vocabulary rate, and permutation tests reject equality on every
measure. The ratio grows with sample size, so 1.28 belongs to the paper's 20,000-word design. It is
a modest excess, not a fixed size of the difference.

**Near-categorical locally.** For *same-referent concepts*, things that are the same in both countries
where only the word differs, the typical Sri Lankan outlet uses the Sri Lankan form at a rate of
0.75 or more (to two decimals) for 10 of the 13 measured concepts, and the typical Indian outlet at most 0.02. Three
concepts are mixed inside Sri Lankan news: *rupee* (0.66), *patient* (0.59) and *officer* (0.23).

| Concept | Sri Lankan form | Indian form | SL / IN |
|---|---|---|---|
| police\* | பொலிஸ் | போலீஸ் / காவல்துறை | .96 / .00 |
| hospital\* | வைத்தியசாலை | மருத்துவமனை | .91 / .00 |
| school\* | பாடசாலை | பள்ளி | .98 / .00 |
| rupee\* | ரூபா | ரூபாய் / ரூ | .66 / .00 |
| journalist\* | ஊடகவியலாளர் | செய்தியாளர் | .85 / .02 |
| Toronto\* | ரொறன்ரோ | டொராண்டோ | too rare |
| date | திகதி | தேதி | .99 / .00 |
| government | அரசாங்கம் | அரசு | .86 / .02 |
| lawyer | சட்டத்தரணி | வழக்கறிஞர் | .98 / .00 |
| doctor | வைத்தியர் | மருத்துவர் | .78 / .00 |
| patient | நோயாளர் | நோயாளி | .59 / .00 |
| commission | ஆணைக்குழு | ஆணையம் | .97 / .00 |
| lakh | இலட்சம் | லட்சம் | .75 / .02 |
| officer | உத்தியோகத்தர் | அதிகாரி | .23 / .00 |

*SL / IN*: share of a concept's occurrences in the Sri Lankan form, for a typical Sri Lankan and a
typical Indian outlet group (mixed-effects model). \*: listed before any data were inspected. The
pairs were compiled with model assistance and checked by the authors, who are native speakers of
Sri Lankan Tamil, after the analysis.

**Four families of conventions.** Of 113 pre-declared features of spelling, vocabulary and
morphology, 61 pass a rule that requires significance across outlets, a margin over random
within-country halves and at least 80% of each country's outlets on their own side. The split
recurs in four families:

| Family | Sri Lankan forms | Indian forms | SL / IN |
|---|---|---|---|
| Loan spelling (October, dollar, February) | ஒக்டோபர், டொலர், பெப்ரவரி | அக்டோபர், டாலர், பிப்ரவரி | 0.74 / 0.00 |
| Initial இ before ர and ல (army, secret, bribe) | இராணுவம், இரகசியம், இலஞ்சம் | ராணுவம், ரகசியம், லஞ்சம் | 0.75 / 0.07 |
| Sanskrit-origin formal words (exam, science, development) | பரீட்சை, விஞ்ஞான, அபிவிருத்தி | தேர்வு, அறிவியல், வளர்ச்சி | 0.75 / 0.03 |
| Tamil coinages over Hindustani loans (complaint, bail, bill) | முறைப்பாடு, பிணை, சட்டமூலம் | புகார், ஜாமீன், மசோதா | 0.86 / 0.05 |
| Morphology: present tense | -கின்றது | -கிறது | 0.56 / 0.04 |
| Morphology: nominaliser (per 10k words) | -ப்பட்டமை, -ந்தமை | -அது, என்பது | 10.1 / 0.0 |

*SL / IN*: median over outlet groups of the share of the Sri Lankan-type form, or per 10k words for
the nominaliser. Each family keeps its direction in 2020–2022 with only the authors' own Indian
crawls, and in Sri Lankan parliamentary, official and academic text. Some expected differences do
not hold: the overall rate of Grantha letters is the same in both countries. These conventions are
known; the paper adds their measurement per outlet, against within-country baselines.

## Is it more than a word list?

![Control ladder: macro-F1 on held-out outlet groups for each rung of the ladder and for the diagnostic models, with the pseudo-country null; from R1 to R3 the score barely changes.](images/classifier-control-ladder.png)

A logistic-regression classifier on character and word n-grams of masked 40–120-word passages is
tested on outlet groups it never saw. A *control ladder* removes one more source of signal per
rung: R0 raw text; R1 entities masked (main condition); R2 also 34 referent and institution
patterns masked; R3 also both forms of every concept mapped to one token; R4 only the 100 or 300
most frequent words kept.

- R1 reaches macro-F1 0.980 [0.972, 0.985], against a pseudo-country null of 0.49 (maximum 0.54).
- Masking referents and neutralising concepts costs 0.007 (R3: 0.973 [0.965, 0.979]). The 100 most
  frequent words alone reach 0.86.
- A model that sees only the concept counts reaches 0.80 with all 14 concepts and 0.64 with the
  six pre-registered ones; a model that sees everything except them keeps 0.98. By the
  pre-registered rule, the word-list explanation is rejected.
- All 15 Holm-corrected tests pass. All scores come from a linear classifier; fine-tuned encoders
  were not evaluated.

**Caveats.**

- Scores this close to 1 may partly reflect topic and source format rather than variety. Format is
  not the cause: without Varta text, and with punctuation and whitespace removed, the R3 score stays
  at 0.963 [0.948, 0.970]. Topic remains open: within COVID news alone R3 reaches 0.96, but the
  international subset (92 passages) is too small to read.
- Topic controls do not settle this. Topics from non-negative matrix factorisation alone reach 0.91.
  Balancing on these topics leaves 0.966, and on a variety-blind topic labeller 0.979. But the
  labeller fails its validity rule (held-out Indian accuracy 0.72–0.98, below the 0.8 threshold for
  one group), so this result is not validated.
- The event-matched check is underpowered by its pre-registered rule, which requires 100 pairs
  confirmed by native speakers; none of the 219 automatic pairs was confirmed. Descriptively, the
  classifier picks the Sri Lankan side in 0.97 of pairs, but topics alone reach 0.93.

**Within Sri Lanka.** Tamil-first local outlets, Colombo broadcasters and diaspora outlets have
similar Sri Lankan-form rates (0.82, 0.70 and 0.75; Indian 0.016), so a translated broadcaster style
is not supported. *Police* varies most by outlet: a few groups mostly write the Indian காவல்துறை,
while most others write பொலிஸ் in at least 82% of cases. With few groups per tier, this is
descriptive.

## The corpus

![Words per stratum and year of publication; darker cells hold more words.](images/corpus-coverage-by-stratum-and-year.png)

| Stratum | Sources | Documents | Million words | % of words | % *variety* |
|---|---:|---:|---:|---:|---:|
| *News* | *77* | *1,788,204* | *256.8* | *86.8* | *60* |
| National | 20 | 679,696 | 92.3 | 31.2 | 46 |
| Northern | 11 | 225,848 | 29.8 | 10.1 | 63 |
| Eastern | 7 | 130,489 | 16.7 | 5.7 | 84 |
| Upcountry | 7 | 63,167 | 8.08 | 2.7 | 69 |
| Muslim | 8 | 243,650 | 39.4 | 13.3 | 72 |
| Diaspora-run | 24 | 445,354 | 70.5 | 23.8 | 65 |
| Official | 9 | 45,571 | 28.2 | 9.5 | 26 |
| *Other* | *33* | *34,160* | *10.9* | *3.7* | *63* |
| Religious organisations | 6 | 6,012 | 1.04 | 0.4 | 100 |
| Cultural heritage | 9 | 8,952 | 2.20 | 0.7 | 41 |
| Academic | 8 | 574 | 1.90 | 0.6 | 100 |
| Wikimedia (topic) | 4 | 7,891 | 1.48 | 0.5 | 0 |
| Public-domain books | 5 | 10,681 | 3.45 | 1.2 | 70 |
| Author-released books | 2 | 50 | 0.88 | 0.3 | 78 |
| **Total** | **119** | **1,867,935** | **295.9** | **100** | **57** |

*% variety*: share of the row's words labelled *variety*, that is, Sri Lankan Tamil writing with
positive evidence (Sri Lankan writers, no translation and, for news, a signal that the item is
about Sri Lanka). Translations, world and Indian news items are labelled *none*, and Wikimedia
pages selected by category are *topic*.

Collection honoured robots.txt and AI-training opt-outs. Processing normalises encoding only, drops
non-content, non-Tamil and garbled documents, removes duplicates across sources and masks contact
and identity numbers. 90.4% of SLTC's words are at URLs that none of FineWeb2, HPLT v2 and GlotCC
holds. The release has three rights tiers: *open* (49,397 documents, 29.0M words: official texts,
public-domain books and openly licensed text), *gated research* (1,814,431 documents, 266.0M
words: news and modern writing, for non-commercial research) and *undecided* (4,107 documents,
0.9M words). The tiers are the authors' own conservative reading of each source's rights, not
legal advice.

## Tool results

On held-out Sri Lankan (SL) and Indian (IN) outlets:

| Tool and measure | System | SL | IN |
|---|---|---:|---:|
| Tokenizer: tokens per word (lower is better) | SLTC 48k | 1.72 | 1.63 |
| | Agaram (64k) | 1.77 | 1.56 |
| | IndicBERT v2 | 1.81 | 1.58 |
| | Llama-3.1 | 12.98 | 12.06 |
| Spell checker: correction F0.5 (higher is better) | SLTC | 0.80 | 0.84 |
| | Frequency dictionary | 0.59 | 0.62 |
| Word completer: keystrokes saved, % (higher is better) | SLTC (28 MB) | 51.9 | 42.2 |
| | Frequency list | 40.8 | 35.0 |
| | Indian-trained | 31.7 | 44.8 |

With equal training text (3.25M words of news), a completer trained on Sri Lankan news saves 47.3%
of keystrokes on Sri Lankan news and one trained on Indian news 31.7%; on Indian news the order
reverses (36.9% against 44.8%). Each model does best on its own country's news. Installation and
usage are in the [README](README.md#tools).

## Limitations

- **Scope.** The analysis measures edited news from 2019–2026. Colloquial writing, literature and
  speech are outside its claims, and the divergence there is likely larger. Official text is
  partly translated from Sinhala and is not used in the variety analyses.
- **Composition.** SLTC is not a balanced sample of Sri Lankan Tamil writing: 87% of its words are in
  the news strata, and 81% come from sources whose genre is news. Literature, religious and educational writing are small, and the Eastern and
  Upcountry strata rest on few outlets. Sources that opt out of AI training or require permission
  are absent, so the corpus over-represents outlets that publish openly on the web.
- **Labels.** Labels are assigned per outlet. The *variety* label needs positive evidence and errs
  toward *none*. Indian copy inside Sri Lankan outlets is caught only through topic signals.
- **Quality.** The quality review was model-assisted and based on samples. OCR and legacy-font text
  is flagged but not corrected.
- **Lists.** The concept pairs, convention features, web-audit site labels, referent terms,
  masking gazetteer, outlet tiers and translation formulae were compiled with model assistance. The
  authors, who are native speakers of Sri Lankan Tamil, checked them after the confirmatory analysis and left them
  unchanged. They judged 11 of 78 convention pairs not equivalent, were unsure of or disagreed with 6 of 21 outlet
  tiers, and read 6 of 13 translation formulae as not typical of translated text. Independent annotators did not check the
  lists, and the event pairs and the spell checker's test items were not checked.
- **Tools.** The tools were compared only with simple baselines and reference tokenizers. The spell
  checker's test errors are synthetic, and no person typed with the completer.
- **Absence claims** ("to our knowledge") rest on targeted searches, not exhaustive surveys.
