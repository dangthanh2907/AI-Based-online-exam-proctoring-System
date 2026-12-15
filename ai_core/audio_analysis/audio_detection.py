import time
import queue
import sys
import numpy as np

class AudioDetector:
    def __init__(self):
        import pyaudio  # chỉ cần khi đọc micro cục bộ (main_webcam), không dùng trên server
        self._pyaudio = pyaudio
        self.CHUNK = 2048
        self.FORMAT = pyaudio.paInt16
        self.CHANNELS = 1
        self.RATE = 48000
        self.SOUND_THRESHOLD = 800 #thử t/tế để cân nhắc (tùy chỉnh)
        self.data_queue = queue.Queue(maxsize=5) #5block -> no tràn ram
        self.audio = pyaudio.PyAudio()
        self.stream = self.audio.open(
            format=self.FORMAT,
            channels=self.CHANNELS,
            rate=self.RATE,
            input=True,
            frames_per_buffer=self.CHUNK,
            stream_callback=self.callback
        )
        self.stream.start_stream()

    def callback(self, in_data, frame_count, time_info, status):
        try:
            #tràn thì bỏ cũ nhất
            if self.data_queue.full():
                self.data_queue.get_nowait()
            self.data_queue.put_nowait(in_data)
        except Exception:
            pass

        return (None, self._pyaudio.paContinue)

    def detect(self):
        try:
            if self.data_queue.empty():
                return {
                    "status": "silent",
                    "sound_detected": False,
                    "volume": 0,
                    "timestamp": time.time()
                }
            #clean queue lấy block ms nhất
            latest_data = None
            while not self.data_queue.empty():
                latest_data = self.data_queue.get_nowait()

            if latest_data is None:
                return {
                    "status": "silent",
                    "sound_detected": False,
                    "volume": 0,
                    "timestamp": time.time()
                }

            audio_np = np.frombuffer(latest_data, dtype=np.int16)
            volume = int(np.max(np.abs(audio_np)))
            sound_detected = volume > self.SOUND_THRESHOLD
            return {
                "status": "sound_detected" if sound_detected else "silent",
                "sound_detected": sound_detected,
                "volume": volume,
                "timestamp": time.time()
            }

        except Exception as e:
            return {
                "status": "error",
                "sound_detected": False,
                "volume": 0,
                "error": str(e),
                "timestamp": time.time()
            }

    def release(self):
        try:
            if self.stream.is_active():
                self.stream.stop_stream()
            self.stream.close()
            self.audio.terminate()
        except Exception as e:
            print(f"[AudioDetector] Release Error: {e}")

#chạy thử
# if __name__ == "__main__":
#     detector = AudioDetector()
#     try:
#         while True:
#             result = detector.detect()
#             sys.stdout.write(
#                 f"\rSTATUS: {result['status'].upper():<16}"
#                 f" | SOUND: {str(result['sound_detected']):<5}"
#                 f" | VOLUME: {result['volume']:>5}"
#             )
#             sys.stdout.flush()
#             time.sleep(0.033)
#     except KeyboardInterrupt:
#         print("\n\n[STOPPED] Releasing Audio Device...")
#         detector.release()
#         print("[DONE] Audio released")