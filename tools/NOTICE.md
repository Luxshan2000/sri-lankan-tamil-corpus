# Notice: SLTC tool code and model files

## Code

The Python code in `sltc_tools/` and `tests/` is under the MIT licence (see `LICENSE` at the top of
the repository).

## Model files

The files in `sltc_tools/models/` are not under the MIT licence. They are derived from the SLTC
corpus, and the authors release them under the same non-commercial research terms as the corpus
(SLTC Research Access Terms v1.0, which allow models trained on the corpus to be released for
non-commercial research):

1. Use the model files only for non-commercial research and education.
2. You may share unmodified copies of the model files for non-commercial research, together with
   this notice.
3. Do not try to rebuild corpus text from the model files.
4. Do not use the model files, or tools built with them, to identify, profile or contact people,
   for surveillance, or to infer a person's origin, ethnicity, community, religion or political
   opinion.
5. Cite the SLTC paper (see `CITATION.cff` at the top of the repository).

The model files are provided "as is", without warranty of any kind. These terms were written by
the authors and are not legal advice. For other uses, please open an issue in the repository.

| Folder | Tool | Built from |
|---|---|---|
| `models/tokenizer/` | Tokenizer `sltc_ta_48k` (SentencePiece model) | A sample of 42.8M words of SLTC v1.0 (open and gated research tiers) |
| `models/spell/` | Spell checker: word list with counts, bigram model, error costs, settings | SLTC v1.0 (clean, training-eligible documents); the word list also counts words in a sample of Indian Tamil news, used only to accept Indian spellings |
| `models/completer/lk_default/` | Word completer (trigram model) | SLTC v1.0 documents labelled *variety* (open and gated research tiers) |

The Indian sample behind the spell checker's word counts consists of the authors' own crawls of
Indian Tamil news sites and of Tamil articles from the Varta dataset (Aralikatte et al., 2023,
<https://huggingface.co/datasets/rahular/varta>, CC BY 4.0). Only single words and their counts
from this sample are included, not article text.

No model was trained on text outside these sources. `models/SHA256SUMS` lists a checksum for
every model file.
