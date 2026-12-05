# Voice Activity Detection

VAD estimates speech versus non-speech regions. The audio workspace exposes a standalone Silero or energy detector using 20 ms RMS frames and a minimum active interval. A sudden transient or steady noise can raise RMS and cause false positives. Quiet or low-energy speech can be missed.

The Whisper job can use Silero, which predicts speech probabilities from windows and postprocesses with thresholds, minimum durations and padding. Removing non-speech reduces work and can reduce silence hallucinations. Padding protects boundary phonemes. VAD provides timing. Anonymous speaker grouping requires diarization.

Evaluate sample-level precision, recall and F1 against interval annotations. The current report uses a silence-padding proxy with the original utterance envelope as the reference. Work requiring accurate speech boundaries should use human time annotations and a stated tolerance.
