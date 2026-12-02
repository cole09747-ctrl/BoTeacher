"""Trình phát âm thanh dùng chung trong giao diện người dùng."""

import os
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class SharedAudioPlayer:
    """Trình phát âm thanh dùng chung cho toàn bộ giao diện."""
    _player = None
    _audio_out = None

    @classmethod
    def play(cls, file_path: str):
        if not file_path or not os.path.exists(file_path):
            return
        if cls._player is None:
            cls._player = QMediaPlayer()
            cls._audio_out = QAudioOutput()
            cls._player.setAudioOutput(cls._audio_out)

        cls._player.stop()
        cls._player.setSource(QUrl.fromLocalFile(file_path))
        cls._player.play()

    @classmethod
    def stop(cls):
        if cls._player:
            cls._player.stop()
