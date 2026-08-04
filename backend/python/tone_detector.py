# tone_detector.py
import librosa
import numpy as np

def detect_tone(path):
    try:
        y, sr = librosa.load(path, sr=16000)

        if len(y) < sr * 1:
            return "Neutral"

        # Energy
        rms = np.mean(librosa.feature.rms(y=y))

        # Pitch
        pitches, mags = librosa.piptrack(y=y, sr=sr)
        pitch_vals = pitches[pitches > 0]

        if len(pitch_vals) == 0:
            return "Neutral"

        pitch_mean = np.mean(pitch_vals)
        pitch_std = np.std(pitch_vals)

        # ---- DEBUG (optional, keep during testing)
        print("RMS:", rms)
        print("Pitch Mean:", pitch_mean)
        print("Pitch Std:", pitch_std)

        # ---- DECISION LOGIC
        if rms > 0.035 and pitch_std > 60:
            return "Urgent"

        if pitch_std > 35:
            return "Happy"

        if pitch_mean < 140 and pitch_std < 20:
            return "Serious"

        return "Neutral"

    except Exception as e:
        print("Tone detection error:", e)
        return "Neutral"
