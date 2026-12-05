# Digital audio fundamentals

A sound wave is a pressure variation. Amplitude measures the size of the variation, frequency counts cycles per second, phase locates a cycle relative to a reference, and wavelength is propagation speed divided by frequency. A microphone and ADC convert a continuous signal into samples. Pulse-code modulation stores quantized sample amplitudes. A PCM frame contains a simultaneous sample for every channel. Buffers hold blocks of frames, and duration is frame count divided by sample rate.

The Nyquist frequency is half the sample rate. Frequencies above it can fold into the sampled band as aliases unless filtered before sampling. Raising the sample rate later adds samples by interpolation and cannot restore discarded information. Telephony often uses 8 kHz, speech recognizers commonly use 16 kHz mono, synthesis often uses 22.05 or 24 kHz, and 44.1 and 48 kHz appear in music and video.

Bit depth limits available amplitude levels. Quantization introduces error, while clipping saturates peaks and distorts them. dBFS measures against digital full scale. Dynamic range spans between usable low level and peak capacity. Signal-to-noise ratio compares signal power to noise power using 10 log10 of the ratio. Uncompressed PCM bitrate is sample rate times bit depth times channel count. At 16 kHz, 16-bit mono requires 256 kbit/s.

WAV usually stores PCM. FLAC compresses losslessly, while MP3, AAC and Opus discard information for smaller files. M4A, Ogg and WebM are containers and can carry compatible codecs. Inspect a file using `ffprobe -v error -show_format -show_streams input.webm`. Extract and normalize the audio representation using `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le output.wav`.
