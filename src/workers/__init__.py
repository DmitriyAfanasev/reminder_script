from .dialog_worker import ShowDialogWorker as ShowDialogWorker
from .sound_worker import PlayAudioWorker as PlayAudioWorker

"""
Отдельные потоки для работы с диалогами и звуком (для того, чтобы не мешать работе основного потока в UI).
"""