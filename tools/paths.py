"""Where the outside programs and the disc live (installs shared with Space Griffon, not copied)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = os.path.abspath(os.path.join(ROOT, ".."))                 # ...\Downloads\claude
EXT = os.environ.get("YM_EXT", os.path.join(CLAUDE, "Space Griffon", "tools", "ext"))
REDUX = os.path.join(EXT, "pcsx-redux", "pcsx-redux.exe")
DUCKSTATION = os.path.join(EXT, "duckstation", "duckstation-qt-x64-ReleaseLTCG.exe")
BIOS_JP = os.path.join(EXT, "duckstation", "bios", "SCPH1000.BIN")   # Japanese BIOS v1.0
BIOS_US = os.path.join(EXT, "duckstation", "bios", "SCPH1001.BIN")
FFMPEG = os.path.join(EXT, "ffmpeg", "ffmpeg.exe")
FFPROBE = os.path.join(EXT, "ffmpeg", "ffprobe.exe")
GHIDRA = os.path.join(EXT, "ghidra_12.1.4_PUBLIC")
WHISPER = os.path.join(CLAUDE, "SubtitleEdit-Windows-x64")

# One Redump dump (Tatsunoko Fight, SLPS-02939). Track 2 = CD audio.
VER = "rev0"
NAME = "Tatsunoko Fight (Japan)"
DISC = os.path.join(ROOT, NAME + ".cue")
BIN = os.path.join(ROOT, NAME + " (Track 1).bin")
BIN2 = os.path.join(ROOT, NAME + " (Track 2).bin")
DISCDIR = os.path.join(ROOT, "work", "disc")                      # tools/disc.py extract
