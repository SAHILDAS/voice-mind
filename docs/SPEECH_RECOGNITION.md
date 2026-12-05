# Speech recognition

ASR estimates written text from an acoustic signal. A phoneme is a contrastive sound unit, a grapheme is a written unit, and subword tokenization encodes words as reusable pieces. Traditional pipelines combine a pronunciation lexicon, acoustic model, and language model. End-to-end neural systems learn mappings between acoustic features and output tokens.

CTC scores variable-length sequences through frame alignments with blank symbols and collapse rules. Transducers combine acoustic and label histories and can support native streaming. Attention-based sequence-to-sequence systems encode audio and autoregressively generate text. A greedy decoder selects a single token at each step. Beam search maintains several candidates and uses additional compute. A larger beam can change errors without guaranteeing better transcripts.

Language detection, script, segment timestamps, and word alignment are separate capabilities. This app displays segment timestamps. Noise, overlapping speech, accents, code-switching and uncommon terms can change recognition behavior. Compare normalized WER and CER per language and inspect error patterns alongside scores.
