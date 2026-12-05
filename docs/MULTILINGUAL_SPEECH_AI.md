# Multilingual speech AI

The selected multilingual Whisper model offers English and Hindi selection in VoiceMind, and automatic detection can produce other language labels. Language selection changes the decoder prompt. A short or mixed-language recording may receive an incorrect auto label, or a decoder may generate the wrong script. Devanagari Hindi and Odia script should be evaluated separately, with normalization that preserves script marks.

Different languages receive different amounts and types of training data. Cross-lingual transfer helps but leaves gaps in dialect coverage and vocabulary. The evaluation compares automatic and forced decoding for English and Hindi. It does not generalize those results across accents or code-switching.

Stock Whisper has no Odia language token. An IndicConformer variant supporting Odia is an optional extension. English Alba is the only enabled synthesis voice. A Hindi or Odia TTS voice needs its own model, runtime compatibility check, permissions, and listening evaluation. Speech translation targets English in the included Whisper experiment. A cascade can use a separate text translation model and a compatible target voice.
